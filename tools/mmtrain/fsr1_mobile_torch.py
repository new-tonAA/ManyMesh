"""Differentiable CPU transcription of Filament's mobile FSR1 EASU + RCAS path.

This is research-only. Keep it separate from Filament production code until
forward parity and gradient fidelity against the actual renderer are measured.
The input/output tensors use top-left-origin RGB in [0, 1]; shader math runs in
bottom-left texture coordinates to match Vulkan.
"""

from __future__ import annotations

import torch


def _gather4(image: torch.Tensor, px: torch.Tensor, py: torch.Tensor) -> torch.Tensor:
    """Match fsr_easu_mobile.mat's gather component order and clamp addressing."""
    height, width, _ = image.shape
    # This is the integer base used by Filament's no-gather shader fallback.
    ix = torch.trunc(px * width - 0.5).to(torch.int64)
    iy = torch.trunc(py * height - 0.5).to(torch.int64)
    x0 = ix.clamp(0, width - 1)
    x1 = (ix + 1).clamp(0, width - 1)
    y0 = iy.clamp(0, height - 1)
    y1 = (iy + 1).clamp(0, height - 1)
    # GLSL textureGather order: lower-left, lower-right, upper-right, upper-left.
    return torch.stack((image[y1, x0], image[y1, x1],
                        image[y0, x1], image[y0, x0]), dim=-2)


def _sample_linear(image: torch.Tensor, u: torch.Tensor, v: torch.Tensor) -> torch.Tensor:
    """Bilinear textureLod(..., 0) with clamp-to-edge sampler addressing."""
    height, width, _ = image.shape
    x = u * width - 0.5
    y = v * height - 0.5
    x_floor = torch.floor(x)
    y_floor = torch.floor(y)
    x0 = x_floor.to(torch.int64).clamp(0, width - 1)
    x1 = (x_floor.to(torch.int64) + 1).clamp(0, width - 1)
    y0 = y_floor.to(torch.int64).clamp(0, height - 1)
    y1 = (y_floor.to(torch.int64) + 1).clamp(0, height - 1)
    fx = (x - x_floor).unsqueeze(-1)
    fy = (y - y_floor).unsqueeze(-1)
    top = image[y0, x0] * (1.0 - fx) + image[y0, x1] * fx
    bottom = image[y1, x0] * (1.0 - fx) + image[y1, x1] * fx
    return top * (1.0 - fy) + bottom * fy


def _easu_tap(off_x: torch.Tensor, off_y: torch.Tensor,
              direction: torch.Tensor, length: torch.Tensor,
              lobe: torch.Tensor, clip: torch.Tensor,
              colors: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    # A single shader call handles two adjacent taps in parallel.
    dx = off_x * direction[..., 0:1] + off_y * direction[..., 1:2]
    dy = off_x * -direction[..., 1:2] + off_y * direction[..., 0:1]
    dx = dx * length[..., 0:1]
    dy = dy * length[..., 1:2]
    distance2 = (dx * dx + dy * dy).clamp(max=clip.unsqueeze(-1))
    wb = (0.4 * distance2 - 1.0).square()
    wa = (lobe.unsqueeze(-1) * distance2 - 1.0).square()
    wb = 25.0 / 16.0 * wb - (25.0 / 16.0 - 1.0)
    weights = wb * wa
    return (colors * weights.unsqueeze(-1)).sum(dim=-2), weights.sum(dim=-1)


def _easu_mobile(image: torch.Tensor) -> torch.Tensor:
    input_height, input_width, _ = image.shape
    output_height, output_width = input_height * 2, input_width * 2
    dtype, device = image.dtype, image.device
    iy = torch.arange(output_height, dtype=dtype, device=device).view(-1, 1)
    ix = torch.arange(output_width, dtype=dtype, device=device).view(1, -1)

    # FsrEasuCon for a full viewport at exact 2x scaling.
    pp_x = ix * 0.5 - 0.25
    pp_y = iy * 0.5 - 0.25
    tc_x = (pp_x + 0.5) / input_width
    tc_y = (pp_y + 0.5) / input_height
    s_a = _sample_linear(image, tc_x, tc_y - 1.0 / input_height)
    s_b = _sample_linear(image, tc_x - 1.0 / input_width, tc_y)
    s_c = _sample_linear(image, tc_x, tc_y)
    s_d = _sample_linear(image, tc_x + 1.0 / input_width, tc_y)
    s_e = _sample_linear(image, tc_x, tc_y + 1.0 / input_height)

    l_a = s_a[..., 0] * 0.5 + s_a[..., 1]
    l_b = s_b[..., 0] * 0.5 + s_b[..., 1]
    l_c = s_c[..., 0] * 0.5 + s_c[..., 1]
    l_d = s_d[..., 0] * 0.5 + s_d[..., 1]
    l_e = s_e[..., 0] * 0.5 + s_e[..., 1]

    dc, cb = l_d - l_c, l_c - l_b
    len_x = torch.maximum(dc.abs(), cb.abs()).clamp_min(1e-12).reciprocal()
    dir_x = l_d - l_b
    len_x = (dir_x.abs() * len_x).clamp(0.0, 1.0).square()
    ec, ca = l_e - l_c, l_c - l_a
    len_y = torch.maximum(ec.abs(), ca.abs()).clamp_min(1e-12).reciprocal()
    dir_y = l_e - l_a
    len_y = (dir_y.abs() * len_y).clamp(0.0, 1.0)
    edge_length = len_y.square() + len_x
    direction = torch.stack((dir_x, dir_y), dim=-1)
    direction_norm2 = dir_x.square() + dir_y.square()

    # Filament's mobile implementation bypasses the 12-tap path below 1/64.
    bypass = direction_norm2 < (1.0 / 64.0)
    inv_direction_norm = direction_norm2.clamp_min(1e-20).rsqrt()
    direction = direction * inv_direction_norm.unsqueeze(-1)
    edge_length = (edge_length * 0.5).square()
    normalized_norm2 = direction.square().sum(dim=-1)
    max_component = direction.abs().amax(dim=-1).clamp_min(1e-12)
    stretch = normalized_norm2 / max_component
    length = torch.stack((1.0 + (stretch - 1.0) * edge_length,
                          1.0 - 0.5 * edge_length), dim=-1)
    lobe = 0.5 + (0.25 - 0.04 - 0.5) * edge_length
    clip = lobe.clamp_min(1e-12).reciprocal()

    fp_x, fp_y = torch.floor(pp_x), torch.floor(pp_y)
    frac_x, frac_y = pp_x - fp_x, pp_y - fp_y
    # Match FsrEasuCon constants and the mobile shader's p0/p1/p2/p3 offsets.
    p0_x = fp_x / input_width + 1.0 / input_width
    p0_y = fp_y / input_height - 1.0 / input_height
    p1_x = p0_x - 1.0 / input_width
    p1_y = p0_y + 2.0 / input_height
    p2_x = p0_x + 1.0 / input_width
    p2_y = p0_y + 2.0 / input_height
    p3_x = p0_x
    p3_y = p0_y + 4.0 / input_height
    p0_y = p0_y + 1.0 / input_height
    p3_y = p3_y - 1.0 / input_height

    fgcb = _gather4(image, p0_x.expand(output_height, output_width),
                    p0_y.expand(output_height, output_width))
    ijfe = _gather4(image, p1_x.expand(output_height, output_width),
                    p1_y.expand(output_height, output_width))
    klhg = _gather4(image, p2_x.expand(output_height, output_width),
                    p2_y.expand(output_height, output_width))
    nokj = _gather4(image, p3_x.expand(output_height, output_width),
                    p3_y.expand(output_height, output_width))

    # Four taps per edge neighborhood. Gather vectors are RGB; tap pairs share
    # the same two per-channel weights, as in FsrEasuTapF2.
    color_pairs = (fgcb[..., 2:4, :], ijfe[..., 0:2, :],
                   ijfe[..., 2:4, :], klhg[..., 0:2, :],
                   klhg[..., 2:4, :], nokj[..., 0:2, :])
    off_x_pairs = ((1.0 - frac_x, 0.0 - frac_x),
                   (-1.0 - frac_x, 0.0 - frac_x),
                   (0.0 - frac_x, -1.0 - frac_x),
                   (1.0 - frac_x, 2.0 - frac_x),
                   (2.0 - frac_x, 1.0 - frac_x),
                   (0.0 - frac_x, 1.0 - frac_x))
    off_y_pairs = ((-1.0 - frac_y, -1.0 - frac_y),
                   (1.0 - frac_y, 1.0 - frac_y),
                   (0.0 - frac_y, 0.0 - frac_y),
                   (1.0 - frac_y, 1.0 - frac_y),
                   (0.0 - frac_y, 0.0 - frac_y),
                   (2.0 - frac_y, 2.0 - frac_y))

    accum = torch.zeros_like(s_c)
    weight_sum = torch.zeros_like(lobe)
    for colors, pair_x, pair_y in zip(color_pairs, off_x_pairs, off_y_pairs):
        ox = torch.stack(pair_x, dim=-1)
        oy = torch.stack(pair_y, dim=-1)
        color_accum, weight_accum = _easu_tap(
            ox, oy, direction, length, lobe, clip, colors)
        accum = accum + color_accum
        weight_sum = weight_sum + weight_accum
    sharpened = accum / weight_sum.clamp_min(1e-12).unsqueeze(-1)
    return torch.where(bypass.unsqueeze(-1), s_c, sharpened)


def _rcas(image: torch.Tensor, sharpness: float = 0.9) -> torch.Tensor:
    height, width, _ = image.shape
    padded = torch.nn.functional.pad(image.permute(2, 0, 1).unsqueeze(0),
                                     (1, 1, 1, 1), mode="replicate")[0].permute(1, 2, 0)
    b, d, e, f, h = (padded[0:height, 1:width + 1],
                     padded[1:height + 1, 0:width],
                     padded[1:height + 1, 1:width + 1],
                     padded[1:height + 1, 2:width + 2],
                     padded[2:height + 2, 1:width + 1])
    luma = lambda x: x[..., 2] * 0.5 + (x[..., 0] * 0.5 + x[..., 1])
    b_l, d_l, e_l, f_l, h_l = map(luma, (b, d, e, f, h))
    local_max = torch.maximum(torch.maximum(b_l, d_l), torch.maximum(f_l, h_l))
    local_min = torch.minimum(torch.minimum(b_l, d_l), torch.minimum(f_l, h_l))
    ring_min = torch.minimum(torch.minimum(b, d), torch.minimum(f, h))
    ring_max = torch.maximum(torch.maximum(b, d), torch.maximum(f, h))
    hit_min = ring_min / (4.0 * ring_max).clamp_min(1e-12)
    hit_max = (1.0 - ring_max) / (4.0 * ring_min - 4.0).where(
        (4.0 * ring_min - 4.0).abs() > 1e-12,
        torch.full_like(ring_min, -1e-12))
    lobe_rgb = torch.maximum(-hit_min, hit_max).amax(dim=-1, keepdim=True)
    lobe = torch.maximum(torch.full_like(lobe_rgb, -0.25 + 1.0 / 16.0),
                         torch.minimum(lobe_rgb, torch.zeros_like(lobe_rgb)))
    # Filament passes `2 - 2 * DynamicResolutionOptions.sharpness` to RCAS.
    rcas_strength = 2.0 ** (-(2.0 - 2.0 * sharpness))
    lobe = lobe * rcas_strength
    reciprocal = 1.0 / (4.0 * lobe + 1.0)
    output = (lobe * b + lobe * d + lobe * h + lobe * f + e) * reciprocal
    return output.clamp_min(0.0)


def fsr1_mobile(image: torch.Tensor, sharpness: float = 0.9) -> torch.Tensor:
    """Run Filament HIGH-quality FSR1 on an HxWx3 top-origin RGB tensor."""
    if image.ndim != 3 or image.shape[-1] != 3:
        raise ValueError("expected an HxWx3 RGB tensor")
    if image.dtype not in (torch.float32, torch.float64):
        raise ValueError("expected float32 or float64 RGB input")
    # Vulkan texture coordinates use a bottom-left origin; PNG rows are top-left.
    bottom_up = image.flip(0)
    expanded = _easu_mobile(bottom_up)
    sharpened = _rcas(expanded, sharpness)
    return sharpened.flip(0)

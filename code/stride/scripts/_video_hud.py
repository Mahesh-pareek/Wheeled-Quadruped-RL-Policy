"""Compact telemetry overlay for DHAV-1W MuJoCo replay video."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


_INK = (10, 17, 27, 222)
_EDGE = (112, 153, 178, 150)
_WHITE = (237, 244, 249, 255)
_MUTED = (167, 188, 203, 255)
_CYAN = (88, 205, 234, 255)
_GREEN = (105, 216, 155, 255)
_AMBER = (247, 190, 82, 255)
_RED = (246, 101, 106, 255)
_JOINTS = ("HIP", "THIGH", "CALF", "WHEEL")
_LEGS = ("FL", "FR", "RL", "RR")


def terrain_label(model_path: str) -> str:
    """Return a readable terrain label, including for a robot-only MJCF."""
    stem = Path(model_path).stem.lower()
    if stem == "scene_flat":
        return "FLAT GROUND"
    if stem in {"scene_uneven", "scene_uneven_h06"}:
        return "UNEVEN GROUND (6 cm bumps)"
    m = re.fullmatch(r"scene_uneven_h(\d+)", stem)
    if m:
        return f"UNEVEN GROUND ({int(m.group(1))} cm bumps)"
    if stem == "scene_stairs":
        return "STAIRS (8 cm risers)"
    m = re.fullmatch(r"scene_stairs_h(\d+)(?:a.*)?", stem)
    if m:
        return f"STAIRS ({int(m.group(1))} cm risers)"
    if stem == "scene_drop":
        return "DROP (2.0 m)"
    m = re.fullmatch(r"scene_drop_h(\d+)", stem)
    if m:
        return f"DROP ({int(m.group(1)) / 100:.2f} m)"
    if stem.startswith("scene_"):
        return stem.removeprefix("scene_").replace("_", " ").upper()
    return "NO TERRAIN WRAPPER"


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


class VideoHUD:
    """Draw scenario, motion and per-joint motor telemetry onto RGB frames."""

    def __init__(self, *, width: int, height: int, model_path: str,
                 scenario_json: str | None, actuator_model: str,
                 timestep_s: float) -> None:
        self.width = int(width)
        self.height = int(height)
        self.scale = min(self.width / 960.0, self.height / 540.0)
        self.margin = round(14 * self.scale)
        self.gap = round(12 * self.scale)
        self.left_w = round(354 * self.scale)
        self.left_h = round(204 * self.scale)
        self.right_x = self.margin + self.left_w + self.gap
        self.right_w = self.width - self.margin - self.right_x
        self.right_h = round(204 * self.scale)
        self.terrain = terrain_label(model_path)
        self.actuator_model = str(actuator_model).upper()
        self.timestep_s = float(timestep_s)

        try:
            case = __import__("json").loads(scenario_json) if scenario_json else {}
        except (TypeError, ValueError):
            case = {}
        resolved = case.get("scenario", case)
        self.case_id = str(case.get("case_id") or resolved.get("id") or "rollout")
        self.mode = str(case.get("mode") or "simulation").upper()
        self.payload_kg = float(resolved.get("payload_kg", 0.0))
        self.friction_scale = float(resolved.get("friction_scale", 1.0))
        self.actuator_scale = float(resolved.get("actuator_scale", 1.0))

        self.font_title = _font(max(12, round(15 * self.scale)))
        self.font_body = _font(max(10, round(12 * self.scale)))
        self.font_small = _font(max(9, round(10 * self.scale)))

    def draw(self, frame: np.ndarray, *, time_s: float, duration_s: float,
             cmd_vel: np.ndarray, body_vel: np.ndarray,
             body_ang_vel: np.ndarray, rpy_rad: np.ndarray,
             base_z_m: float, tau_actual: np.ndarray, tau_desired: np.ndarray,
             tau_commanded: np.ndarray, tau_low: np.ndarray,
             tau_high: np.ndarray, joint_speed: np.ndarray) -> np.ndarray:
        image = Image.fromarray(frame).convert("RGBA")
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        cards = ImageDraw.Draw(overlay)
        left = (self.margin, self.margin,
                self.margin + self.left_w, self.margin + self.left_h)
        right = (self.right_x, self.margin,
                 self.right_x + self.right_w, self.margin + self.right_h)
        cards.rounded_rectangle(left, radius=round(10 * self.scale),
                                fill=_INK, outline=_EDGE,
                                width=max(1, round(1.2 * self.scale)))
        cards.rounded_rectangle(right, radius=round(10 * self.scale),
                                fill=_INK, outline=_EDGE,
                                width=max(1, round(1.2 * self.scale)))

        image = Image.alpha_composite(image, overlay)
        draw = ImageDraw.Draw(image)
        x = self.margin + round(13 * self.scale)
        y = self.margin + round(10 * self.scale)
        dy = round(20 * self.scale)
        draw.text((x, y), f"{self.case_id}  |  {self.mode}",
                  font=self.font_title, fill=_WHITE)
        draw.text((x, y + dy), self.terrain, font=self.font_body, fill=_CYAN)

        bar_x = x
        bar_y = y + 2 * dy + round(3 * self.scale)
        bar_w = self.left_w - round(26 * self.scale)
        bar_h = max(4, round(5 * self.scale))
        progress = min(1.0, max(0.0, time_s / max(duration_s, 1e-9)))
        draw.rounded_rectangle((bar_x, bar_y, bar_x + bar_w, bar_y + bar_h),
                               radius=bar_h // 2, fill=(71, 87, 101, 230))
        if progress > 0:
            draw.rounded_rectangle(
                (bar_x, bar_y, bar_x + max(bar_h, round(bar_w * progress)),
                 bar_y + bar_h), radius=bar_h // 2, fill=_CYAN)
        time_y = bar_y + round(7 * self.scale)
        draw.text((bar_x, time_y),
                  f"TIME  {time_s:5.2f} / {duration_s:5.2f} s",
                  font=self.font_body, fill=_WHITE)

        line_y = time_y + dy
        draw.text((x, line_y),
                  f"CMD   vx {cmd_vel[0]:+5.2f}   vy {cmd_vel[1]:+5.2f}   wz {cmd_vel[2]:+5.2f}",
                  font=self.font_body, fill=_MUTED)
        draw.text((x, line_y + dy),
                  f"BODY  vx {body_vel[0]:+5.2f}   vy {body_vel[1]:+5.2f}   wz {body_ang_vel[2]:+5.2f}",
                  font=self.font_body, fill=_WHITE)
        roll, pitch, _yaw = np.degrees(rpy_rad)
        draw.text((x, line_y + 2 * dy),
                  f"POSE  z {base_z_m:4.2f} m  roll {roll:+.1f}  pitch {pitch:+.1f} deg",
                  font=self.font_body, fill=_MUTED)
        dt_ms = self.timestep_s * 1000.0
        draw.text((x, line_y + 3 * dy),
                  f"PHYS  payload {self.payload_kg:.1f} kg  friction x{self.friction_scale:.2f}",
                  font=self.font_small, fill=_MUTED)
        draw.text((x, line_y + 4 * dy),
                  f"ACT  {self.actuator_model} x{self.actuator_scale:.2f}  |  dt {dt_ms:.2f} ms",
                  font=self.font_small, fill=_MUTED)

        self._draw_motors(draw, tau_actual, tau_desired, tau_commanded,
                          tau_low, tau_high, joint_speed)
        return np.asarray(image.convert("RGB"), dtype=np.uint8).copy()

    def _draw_motors(self, draw: ImageDraw.ImageDraw, tau_actual: np.ndarray,
                     tau_desired: np.ndarray, tau_commanded: np.ndarray,
                     tau_low: np.ndarray, tau_high: np.ndarray,
                     joint_speed: np.ndarray) -> None:
        x = self.right_x + round(13 * self.scale)
        y = self.margin + round(10 * self.scale)
        dy = round(20 * self.scale)
        draw.text((x, y), "JOINT MOTOR LOAD", font=self.font_title, fill=_WHITE)
        draw.text((x, y + dy), "delivered torque / speed-adjusted capacity (N.m)",
                  font=self.font_small, fill=_MUTED)

        label_w = round(31 * self.scale)
        pad = round(12 * self.scale)
        usable_w = self.right_w - round(26 * self.scale) - label_w
        cell_w = usable_w / 4.0
        head_y = y + round(2.3 * dy)
        for column, name in enumerate(_JOINTS):
            cx = x + label_w + round(column * cell_w)
            draw.text((cx, head_y), name, font=self.font_small, fill=_CYAN)

        row_top = head_y + round(16 * self.scale)
        row_h = round(25 * self.scale)
        bar_h = max(3, round(4 * self.scale))
        for leg, leg_name in enumerate(_LEGS):
            row_y = row_top + leg * row_h
            draw.text((x, row_y + round(1 * self.scale)), leg_name,
                      font=self.font_body, fill=_WHITE)
            for joint, column in enumerate(range(leg * 4, leg * 4 + 4)):
                cx = x + label_w + round(joint * cell_w)
                actual = float(tau_actual[column])
                capacity = (float(tau_high[column]) if actual >= 0.0
                            else -float(tau_low[column]))
                capacity = max(0.0, capacity)
                ratio = min(1.5, abs(actual) / capacity) if capacity > 1e-8 else 0.0
                if ratio >= 0.95:
                    color = _RED
                elif ratio >= 0.75:
                    color = _AMBER
                else:
                    color = _GREEN
                label = f"{actual:+4.1f}/{capacity:4.1f}"
                draw.text((cx, row_y), label, font=self.font_small, fill=_WHITE)
                bw = max(16, round(cell_w - pad))
                by = row_y + round(14 * self.scale)
                draw.rounded_rectangle((cx, by, cx + bw, by + bar_h),
                                       radius=bar_h // 2, fill=(69, 83, 97, 255))
                if ratio > 0:
                    draw.rounded_rectangle(
                        (cx, by, cx + max(bar_h, round(bw * min(1.0, ratio))),
                         by + bar_h), radius=bar_h // 2, fill=color)

        clipped = int(np.count_nonzero(np.abs(tau_desired - tau_commanded) > 1e-3))
        peak_speed = float(np.max(np.abs(joint_speed))) if len(joint_speed) else 0.0
        peak_torque = float(np.max(np.abs(tau_actual))) if len(tau_actual) else 0.0
        footer_y = self.margin + self.right_h - round(19 * self.scale)
        draw.text((x, footer_y),
                  f"clipped {clipped:2d}/16   peak joint speed {peak_speed:4.1f} rad/s   "
                  f"peak delivered {peak_torque:4.1f} N.m",
                  font=self.font_small, fill=_MUTED)

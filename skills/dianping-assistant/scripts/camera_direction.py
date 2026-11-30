"""Deterministic phase-one venue camera selection."""
import argparse
import json

def select_camera(scene, mood="neutral", activity="none", explicit="auto", room=True):
    reason = "scene"
    if explicit != "auto":
        mode, reason = explicit, "explicit"
    elif not room:
        mode, reason = ("fixed" if activity == "hands_busy" else "selfie"), "space"
    elif scene == "table" or scene == "cafe" or mood == "low" or activity == "hands_busy":
        mode = "friend"
    else:
        mode = "selfie"
    if mode == "fixed":
        return dict(mode=mode, reason=reason, distance_m="0.6–1.2", lens_equivalent_mm="26–35", arms="both free", gaze="natural", geometry="supported stable phone position")
    if mode == "friend":
        return dict(mode=mode, reason=reason, distance_m="1.0–2.0", lens_equivalent_mm="26–50", arms="natural, both away from camera", gaze="off-camera" if mood == "low" else "natural", geometry="preserve visible anchors; estimate only supported camera movement")
    return dict(mode=mode, reason=reason, distance_m="0.4–0.8", lens_equivalent_mm="20–28", arms="one extended unless supported phone", gaze="relaxed", geometry="preserve visible anchors; arm-length perspective")

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--scene", choices=["entrance","table","cafe","other"], required=True)
    p.add_argument("--mood", choices=["neutral","low","happy"], default="neutral")
    p.add_argument("--activity", choices=["none","hands_busy"], default="none")
    p.add_argument("--explicit", choices=["auto","selfie","friend"],default="auto")
    p.add_argument("--limited-space",action="store_true")
    a=p.parse_args()
    print(json.dumps(select_camera(a.scene,a.mood,a.activity,a.explicit,not a.limited_space),ensure_ascii=False,indent=2))

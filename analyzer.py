import math
import os
import cv2
import mediapipe as mp
import numpy as np

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

def calculate_angle(a, b, c):
    """Return the angle ABC in degrees, where B is the joint."""
    a = np.array(a, dtype=float)
    b = np.array(b, dtype=float)
    c = np.array(c, dtype=float)
    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
    angle = abs(radians * 180.0 / np.pi)
    return 360 - angle if angle > 180 else angle

def analyze_video(video_path, activity):
    capture = cv2.VideoCapture(video_path)
    if not capture.isOpened():
        raise ValueError("The video could not be opened by OpenCV.")

    fps = capture.get(cv2.CAP_PROP_FPS) or 25
    frame_width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
    frame_height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) or 0

    knee_angles = []
    reps = 0
    stage = "up"
    hip_y_values = []
    jump_baseline = None
    jump_airborne = False
    processed = 0
    visible_frames = 0
    feedback = []

    with mp_pose.Pose(static_image_mode=False, model_complexity=1,
                      enable_segmentation=False, min_detection_confidence=0.5,
                      min_tracking_confidence=0.5) as pose:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            processed += 1
            # Process every second frame to keep the demo reasonably fast.
            if processed % 2 != 0:
                continue
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            output = pose.process(image_rgb)

            if output.pose_landmarks:
                visible_frames += 1
                landmarks = output.pose_landmarks.landmark
                h, w = frame.shape[:2]

                def point(name):
                    item = landmarks[getattr(mp_pose.PoseLandmark, name).value]
                    return (item.x * w, item.y * h), item.visibility

                left_hip, lh_vis = point("LEFT_HIP")
                left_knee, lk_vis = point("LEFT_KNEE")
                left_ankle, la_vis = point("LEFT_ANKLE")
                right_hip, rh_vis = point("RIGHT_HIP")
                right_knee, rk_vis = point("RIGHT_KNEE")
                right_ankle, ra_vis = point("RIGHT_ANKLE")
                left_shoulder, ls_vis = point("LEFT_SHOULDER")
                right_shoulder, rs_vis = point("RIGHT_SHOULDER")

                # Use the side with better landmark visibility.
                if (lh_vis + lk_vis + la_vis) >= (rh_vis + rk_vis + ra_vis):
                    hip, knee, ankle = left_hip, left_knee, left_ankle
                    visibility = min(lh_vis, lk_vis, la_vis)
                else:
                    hip, knee, ankle = right_hip, right_knee, right_ankle
                    visibility = min(rh_vis, rk_vis, ra_vis)

                if visibility > 0.45:
                    angle = calculate_angle(hip, knee, ankle)
                    knee_angles.append(angle)

                    if activity in {"squat", "lunge"}:
                        # Basic demonstration thresholds; not a clinical assessment.
                        if angle < 105:
                            stage = "down"
                        elif angle > 155 and stage == "down":
                            reps += 1
                            stage = "up"

                    elif activity == "vertical_jump":
                        shoulder_y = (left_shoulder[1] + right_shoulder[1]) / 2
                        hip_y = (left_hip[1] + right_hip[1]) / 2
                        hip_y_values.append(hip_y / h)
                        if jump_baseline is None:
                            jump_baseline = hip_y / h
                        # Smaller image y means the body has moved upward.
                        if (jump_baseline - hip_y / h) > 0.08:
                            jump_airborne = True
                        elif jump_airborne and abs((hip_y / h) - jump_baseline) < 0.035:
                            reps += 1
                            jump_airborne = False
                            jump_baseline = hip_y / h

                mp_drawing.draw_landmarks(frame, output.pose_landmarks, mp_pose.POSE_CONNECTIONS)
                cv2.putText(frame, f"Activity: {activity.replace('_', ' ').title()}",
                            (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 220, 80), 2)
                cv2.putText(frame, f"Reps: {reps}",
                            (15, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 220, 80), 2)

    capture.release()

    average_angle = round(float(np.mean(knee_angles)), 1) if knee_angles else None
    visibility_percent = round((visible_frames / max(1, math.ceil(processed / 2))) * 100, 1)

    if not knee_angles:
        feedback.append("The body was not detected clearly. Try a brighter area and keep your full body visible.")
    else:
        if visibility_percent < 50:
            feedback.append("Body landmarks were visible in only some frames. Keep the camera steady and show your full body.")
        if activity in {"squat", "lunge"}:
            feedback.append("Keep your feet stable and move in a controlled manner.")
            feedback.append("Check that your knees follow the direction of your toes.")
            feedback.append("Use the side view and keep your hips, knees and ankles visible for better analysis.")
        else:
            feedback.append("Land softly with your knees slightly bent.")
            feedback.append("Keep enough space around you and use a stable camera position.")
        feedback.append("This is an educational movement estimate, not medical or injury-risk advice.")

    return {
        "reps": reps,
        "average_knee_angle": average_angle,
        "visibility_percent": visibility_percent,
        "frames_processed": processed,
        "feedback": feedback,
        "angle_samples": [round(float(x), 1) for x in knee_angles[::max(1, len(knee_angles)//30 or 1)]],
        "duration_seconds": round(processed / fps, 1)
    }

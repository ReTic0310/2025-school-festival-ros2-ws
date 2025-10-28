# Complete pose landmarks message
# Contains all 33 body landmarks detected by MediaPipe Pose

std_msgs/Header header

# Array of 33 pose landmarks
# Index mapping follows MediaPipe Pose convention:
# 0: nose, 1-10: face, 11-16: torso, 17-22: arms, 23-28: legs, 29-32: feet
PoseLandmark[] landmarks

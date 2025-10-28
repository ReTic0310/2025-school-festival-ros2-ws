# Single pose landmark point
# Represents one of the 33 body landmarks detected by MediaPipe Pose

# Normalized coordinates (0.0 to 1.0)
float32 x
float32 y

# Depth coordinate (relative to hip)
float32 z

# Confidence scores
float32 visibility  # Likelihood the landmark is visible in the image
float32 presence    # Likelihood the landmark is present in the image

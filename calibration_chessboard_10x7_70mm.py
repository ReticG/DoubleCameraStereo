import numpy as np
import cv2
import matplotlib.pyplot as plt

# Configuration
GRID_SIZE_MM = 70  # 70mm grid spacing
BOARD_WIDTH = 10    # Number of squares horizontally
BOARD_HEIGHT = 7    # Number of squares vertically
INNER_CORNERS_WIDTH = BOARD_WIDTH - 1   # 9 inner corners horizontally
INNER_CORNERS_HEIGHT = BOARD_HEIGHT - 1 # 6 inner corners vertically

# Calculate dimensions in pixels (assuming 300 DPI for print quality)
DPI = 300
MM_PER_INCH = 25.4
PIXELS_PER_MM = DPI / MM_PER_INCH

# Total pattern size (exactly 10×7 squares)
pattern_width_pixels = int(BOARD_WIDTH * GRID_SIZE_MM * PIXELS_PER_MM)
pattern_height_pixels = int(BOARD_HEIGHT * GRID_SIZE_MM * PIXELS_PER_MM)

# Create a white canvas
chessboard = np.ones((pattern_height_pixels, pattern_width_pixels), dtype=np.uint8) * 255

# Calculate grid dimensions in pixels
grid_pixels = int(GRID_SIZE_MM * PIXELS_PER_MM)

# Draw the chessboard pattern (10×7 squares)
for i in range(BOARD_HEIGHT):
    for j in range(BOARD_WIDTH):
        if (i + j) % 2 == 0:
            # Draw black square
            y_start = grid_pixels * i
            y_end = grid_pixels * (i + 1)
            x_start = grid_pixels * j
            x_end = grid_pixels * (j + 1)
            chessboard[y_start:y_end, x_start:x_end] = 0

# Add border and information text
border_size = grid_pixels
chessboard_with_border = np.ones((pattern_height_pixels + 2 * border_size,
                                  pattern_width_pixels + 2 * border_size), dtype=np.uint8) * 255
chessboard_with_border[border_size:border_size+pattern_height_pixels,
                      border_size:border_size+pattern_width_pixels] = chessboard

# Convert to color image for text
chessboard_color = cv2.cvtColor(chessboard_with_border, cv2.COLOR_GRAY2BGR)

# Add information text
font = cv2.FONT_HERSHEY_SIMPLEX
font_scale = 2
font_thickness = 3

info_texts = [
    f"Calibration Chessboard 10x7 Squares",
    f"Inner Corners: 9x6",
    f"Grid Size: {GRID_SIZE_MM}mm",
    f"Print at 300 DPI for accurate scale",
    f"Total Size: {pattern_width_pixels/DPI*25.4:.1f}mm x {pattern_height_pixels/DPI*25.4:.1f}mm"
]

for i, text in enumerate(info_texts):
    cv2.putText(chessboard_color, text,
                (border_size, pattern_height_pixels + border_size + 50 + i*60),
                font, font_scale, (0, 0, 0), font_thickness)

# Save the chessboard pattern
cv2.imwrite('calibration_chessboard_10x7_70mm.png', chessboard_color)

print(f"Chessboard pattern created successfully!")
print(f"Pattern dimensions: {pattern_width_pixels} x {pattern_height_pixels} pixels")
print(f"Physical size: {pattern_width_pixels/DPI*25.4:.1f}mm x {pattern_height_pixels/DPI*25.4:.1f}mm")
print(f"Grid spacing: {GRID_SIZE_MM}mm")
print(f"File saved as: calibration_chessboard_10x7_70mm.png")

# Display the pattern (optional)
plt.figure(figsize=(12, 8))
plt.imshow(chessboard_color, cmap='gray')
plt.title(f"Calibration Chessboard 10×7 Squares ({GRID_SIZE_MM}mm grid, 9×6 inner corners)")
plt.axis('off')
plt.tight_layout()
plt.savefig('chessboard_preview.png', dpi=150, bbox_inches='tight')
plt.show()
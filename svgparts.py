import os
from svgpathtools import svg2paths2
from PIL import Image, ImageDraw, ImageFont
import cairosvg
import math

# --- CONFIGURATION ---
SVG_FILE = 'sample.svg'
OUTPUT_DIR = 'parts'
#FONT_PATH = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'  # Adjust path on Windows or Mac
FONT_SIZE = 10
CANVAS_SIZE = (200, 200)
BACKGROUND_COLOR = (255, 255, 255, 0)  # Transparent background for PNGs

# --- Step 1: Read SVG and extract paths ---
def extract_paths(svg_file):
    paths, attributes, svg_attr = svg2paths2(svg_file)
    return paths, attributes

# --- Step 2: Create a separate SVG for each path ---
def create_path_svgs(paths, attributes):
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    filenames = []
    for i, (path, attr) in enumerate(zip(paths, attributes)):
        label = attr.get('id', f'part_{i+1}')
        svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_SIZE[0]}" height="{CANVAS_SIZE[1]}" viewBox="0 0 {CANVAS_SIZE[0]} {CANVAS_SIZE[1]}">
            <path d="{path.d()}" fill="black" />
        </svg>"""
        svg_filename = os.path.join(OUTPUT_DIR, f'{label}.svg')
        with open(svg_filename, 'w') as f:
            f.write(svg_content)
        filenames.append((label, svg_filename))
    return filenames

# --- Step 3: Convert each SVG to PNG and add name ---
def svg_to_labeled_png(label, svg_path, font):
    png_path = svg_path.replace('.svg', '.png')
    temp_png = svg_path.replace('.svg', '_temp.png')

    # Convert SVG to PNG
    cairosvg.svg2png(url=svg_path, write_to=temp_png, output_width=CANVAS_SIZE[0], output_height=CANVAS_SIZE[1])

    # Open PNG and add label
    image = Image.open(temp_png).convert('RGBA')
    new_img = Image.new('RGBA', (CANVAS_SIZE[0], CANVAS_SIZE[1] + FONT_SIZE + 10), BACKGROUND_COLOR)
    draw = ImageDraw.Draw(new_img)
    new_img.paste(image, (0, FONT_SIZE + 10))

    # Draw label
    draw.text((10, 0), label, fill="black", font=font)
    new_img.save(png_path)
    os.remove(temp_png)
    return png_path

def normalize_path_to_canvas(path, canvas_size):
    xmin, xmax, ymin, ymax = path.bbox()
    width = xmax - xmin
    height = ymax - ymin

    if width == 0 or height == 0:
        return []  # Skip empty path

    scale = min(canvas_size[0] / width, canvas_size[1] / height) * 0.9  # 90% to give padding
    offset_x = (canvas_size[0] - width * scale) / 2
    offset_y = (canvas_size[1] - height * scale) / 2

    points = []
    for seg in path:
        try:
            start = seg.start
            end = seg.end
            x1 = (start.real - xmin) * scale + offset_x
            y1 = (start.imag - ymin) * scale + offset_y
            x2 = (end.real - xmin) * scale + offset_x
            y2 = (end.imag - ymin) * scale + offset_y
            points.append(((x1, y1), (x2, y2)))
        except Exception as e:
            print(f"Error in segment: {e}")
    return points

import re

def extract_color(attr):
    # Check for fill attribute
    fill = attr.get('fill')
    if fill:
        match = re.match(r'url\(#(.+?)\)', fill)
        if match:
            return ("gradient", match.group(1))
        elif fill != 'none':
            return fill

    # Check style attribute
    style = attr.get('style', '')
    for part in style.split(';'):
        if part.strip().startswith('fill:'):
            val = part.split(':')[1].strip()
            match = re.match(r'url\(#(.+?)\)', val)
            if match:
                return ("gradient", match.group(1))
            elif val and val != 'none':
                return val

    # Check stroke if no fill
    stroke = attr.get('stroke')
    if stroke:
        match = re.match(r'url\(#(.+?)\)', stroke)
        if match:
            return ("gradient", match.group(1))
        elif stroke != 'none':
            return stroke

    return "#000000"  # Default to black



def path_to_labeled_png(path, label, font, fill_color="#000000"):
    canvas_w, canvas_h = CANVAS_SIZE
    label_space = FONT_SIZE + 10
    image = Image.new('RGB', (canvas_w, canvas_h + label_space), BACKGROUND_COLOR)
    draw = ImageDraw.Draw(image)

    # Handle gradient label
    if isinstance(fill_color, tuple) and fill_color[0] == "gradient":
        gradient_id = fill_color[1]
        label = f"{label} (gradient fill: #{gradient_id})"
        line_color = "black"  # fallback
    else:
        line_color = fill_color

    draw.text((10, 5), label, fill="black", font=font)

    # Draw path
    segments = normalize_path_to_canvas(path, CANVAS_SIZE)
    for (x1, y1), (x2, y2) in segments:
        draw.line((x1, y1 + label_space, x2, y2 + label_space), fill=line_color, width=2)

    output_path = os.path.join(OUTPUT_DIR, f"{label.replace(' ', '_')}.png")
    image.save(output_path)
    return output_path




# --- Step 4: Combine all PNGs side by side ---
def combine_pngsx(png_paths):
    images = [Image.open(png).convert('RGB') for png in png_paths]
    widths, heights = zip(*(img.size for img in images))

    total_width = sum(widths)
    max_height = max(heights)
    combined_image = Image.new('RGB', (total_width, max_height), (255, 255, 255))

    x_offset = 0
    for img in images:
        combined_image.paste(img, (x_offset, 0))
        x_offset += img.width

    final_path = os.path.join(OUTPUT_DIR, 'combined.jpg')
    combined_image.save(final_path, 'JPEG')
    return final_path


def combine_pngs(png_paths):
    images = [Image.open(png).convert('RGB') for png in png_paths]
    img_width, img_height = images[0].size

    total_images = len(images)
    grid_cols = math.ceil(math.sqrt(total_images))
    grid_rows = math.ceil(total_images / grid_cols)

    combined_width = grid_cols * img_width
    combined_height = grid_rows * img_height

    combined_image = Image.new('RGB', (combined_width, combined_height), (255, 255, 255))

    for idx, img in enumerate(images):
        row = idx // grid_cols
        col = idx % grid_cols
        x = col * img_width
        y = row * img_height
        combined_image.paste(img, (x, y))

    final_path = os.path.join(OUTPUT_DIR, 'combined.jpg')
    combined_image.save(final_path, 'JPEG')
    return final_path



# --- Step 5: Display image ---
def display_image(image_path):
    img = Image.open(image_path)
    img.show()

# --- Main pipeline ---
def main():
    paths, attributes = extract_paths(SVG_FILE)
    #font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
    font = ImageFont.load_default()


    print(f"Found {len(paths)} paths in SVG.")
    svg_files = create_path_svgs(paths, attributes)

    png_paths = []
    for i, (path, attr) in enumerate(zip(paths, attributes)):
        label = attr.get('id', f'part_{i+1}')
        color = extract_color(attr)
        png_path = path_to_labeled_png(path, label, font, fill_color=color)
        png_paths.append(png_path)

    combined_image_path = combine_pngs(png_paths)
    #display_image(combined_image_path)

if __name__ == '__main__':
    main()

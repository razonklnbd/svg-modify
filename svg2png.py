import argparse
import cairosvg

def svg2png(svg_path, png_path, width=200, height=200):
    cairosvg.svg2png(url=svg_path, write_to=png_path, output_width=width, output_height=height)


def main():
    parser = argparse.ArgumentParser(description="Extract and process SVG parts into labeled images.")
    parser.add_argument('svg', help='Path to the input SVG file')
    parser.add_argument('--width', type=int, default=200, help='Width of each part image (default: 200)')
    parser.add_argument('--height', type=int, default=200, help='Height of each part image (default: 200)')
    parser.add_argument('--out', help='Optional output SVG path')
    args = parser.parse_args()

    svg2png(args.svg, args.out, width=args.width, height=args.height)
    print(f"✅ File {args.out} created.")

if __name__ == '__main__':
    main()
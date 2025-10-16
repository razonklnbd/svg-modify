import xml.etree.ElementTree as ET
import argparse
import os

SVG_NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG_NS)

def delete_paths_by_id(root, ids_to_delete):
    removed = []
    for elem in root.findall('.//*[@id]'):
        elem_id = elem.attrib.get('id')
        if elem_id in ids_to_delete:
            parent = root.find(f".//*[@id='{elem_id}']/..")
            if parent is not None:
                parent.remove(elem)
                removed.append(elem_id)
    return removed

def delete_paths_by_index(root, indexes_to_delete):
    paths = root.findall(f'.//{{{SVG_NS}}}path')
    removed_indexes = []
    for i in sorted(indexes_to_delete, reverse=True):
        try:
            elem = paths[i]
            parent = root.find(f".//{{{SVG_NS}}}path[{i+1}]/..")  # XPath is 1-based
            if parent is not None:
                parent.remove(elem)
                removed_indexes.append(i)
        except IndexError:
            print(f"⚠️  No path at index {i}")
    return removed_indexes

def save_svg(tree, input_path, output_path=None):
    if not output_path:
        base, ext = os.path.splitext(input_path)
        output_path = base + '_modified.svg'
    tree.write(output_path, encoding='utf-8', xml_declaration=True)
    print(f"📝 Saved modified SVG to: {output_path}")
    return output_path

def main():
    parser = argparse.ArgumentParser(description="Delete parts from an SVG by ID or index (at least one required).")
    parser.add_argument('svg', help='Path to SVG file')
    parser.add_argument('--ids', nargs='+', help='IDs of parts to delete')
    parser.add_argument('--indexes', nargs='+', type=int, help='Indexes (zero-based) of <path> elements to delete')
    parser.add_argument('--out', help='Optional output SVG path')

    args = parser.parse_args()

    # ✅ Enforce that at least one of --ids or --indexes is provided
    if args.ids is None and args.indexes is None:
        parser.error("You must provide at least one of --ids or --indexes.")

    # Load and parse SVG
    tree = ET.parse(args.svg)
    root = tree.getroot()

    # ✅ Prefer deletion by ID
    if args.ids:
        removed_ids = delete_paths_by_id(root, args.ids)
        print(f"✅ Deleted {len(removed_ids)} paths by ID: {', '.join(removed_ids)}")
    elif args.indexes:
        removed_indexes = delete_paths_by_index(root, args.indexes)
        print(f"✅ Deleted {len(removed_indexes)} paths by index: {', '.join(map(str, removed_indexes))}")

    save_svg(tree, args.svg, args.out)

if __name__ == '__main__':
    main()

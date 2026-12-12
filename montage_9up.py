#!/usr/bin/env python3
"""
Create a 9-up montage of Lotería cards on a background (3×3 grid).
"""

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def create_montage_9up(card_paths, background_color, output_path, tabla_num, version, n_cards, run_id, mode="debug", spacing=20, letter=False):
    """
    Arrange 9 cards in a 3×3 grid on a background.
    Add a small footer with metadata.
    """
    # Card dimensions (from composite_final.py)
    CARD_WIDTH = 750
    CARD_HEIGHT = 1050

    # Grid layout
    COLS = 3
    ROWS = 3
    MARGIN = 30
    FOOTER_HEIGHT = 60

    block_width = COLS * CARD_WIDTH + (COLS - 1) * spacing
    block_height = ROWS * CARD_HEIGHT + (ROWS - 1) * spacing

    if letter:
        montage_width, montage_height = 2550, 3300  # US Letter at 300 DPI
        origin_x = (montage_width - block_width) // 2
        origin_y = (montage_height - block_height) // 2
    else:
        montage_width = MARGIN * 2 + block_width
        montage_height = MARGIN * 2 + block_height + FOOTER_HEIGHT
        origin_x = origin_y = MARGIN

    # Parse background color
    if isinstance(background_color, str) and background_color.startswith("#"):
        r = int(background_color[1:3], 16)
        g = int(background_color[3:5], 16)
        b = int(background_color[5:7], 16)
        bg_rgb = (r, g, b)
    elif background_color.lower() == "cream":
        bg_rgb = (239, 233, 219)  # #EFE9DB
    elif background_color.lower() == "white":
        bg_rgb = (255, 255, 255)
    else:
        bg_rgb = (255, 255, 255)

    # Create montage
    montage = Image.new("RGB", (montage_width, montage_height), bg_rgb)

    # Load and place cards
    for idx, card_path in enumerate(card_paths[:9]):  # Only 9 cards max
        if not Path(card_path).exists():
            print(f"Warning: {card_path} not found, skipping")
            continue

        card = Image.open(card_path).convert("RGB")
        row = idx // COLS
        col = idx % COLS

        x = origin_x + col * (CARD_WIDTH + spacing)
        y = origin_y + row * (CARD_HEIGHT + spacing)

        montage.paste(card, (x, y))

    # Add footer based on mode
    if mode == "card":
        # Card mode: no footer
        pass
    else:
        draw = ImageDraw.Draw(montage)
        footer_y = montage_height - FOOTER_HEIGHT + 20

        # Load font (36pt for all footer elements)
        try:
            footer_font = ImageFont.truetype("fonts/Arvo-Bold.ttf", 36)
        except:
            footer_font = ImageFont.load_default()

        tabla_text = f"TABLA {tabla_num:02d}"
        copyright_text = "© 2026 Vecinos de South Pasadena"

        if mode == "debug":
            # Debug mode: full footer with all metadata
            # A. Left: TABLA NN
            draw.text((MARGIN, footer_y), tabla_text, font=footer_font, fill=(0, 0, 0))

            # B. Center: Copyright info
            bbox = draw.textbbox((0, 0), copyright_text, font=footer_font)
            text_width = bbox[2] - bbox[0]
            center_x = (montage_width - text_width) // 2
            draw.text((center_x, footer_y), copyright_text, font=footer_font, fill=(0, 0, 0))

            # C. Right: Metadata
            card_dir = Path(card_paths[0]).parent.name if card_paths else "?"
            metadata_text = f"V={version} N={n_cards} R={run_id} Dir={card_dir} BG={background_color}"
            bbox = draw.textbbox((0, 0), metadata_text, font=footer_font)
            text_width = bbox[2] - bbox[0]
            right_x = montage_width - MARGIN - text_width
            draw.text((right_x, footer_y + 5), metadata_text, font=footer_font, fill=(64, 64, 64))

        elif mode == "tabla":
            # Tabla mode: table number left, copyright right
            # A. Left: TABLA NN
            draw.text((MARGIN, footer_y), tabla_text, font=footer_font, fill=(0, 0, 0))

            # B. Right: Copyright info (no metadata)
            bbox = draw.textbbox((0, 0), copyright_text, font=footer_font)
            text_width = bbox[2] - bbox[0]
            right_x = montage_width - MARGIN - text_width
            draw.text((right_x, footer_y), copyright_text, font=footer_font, fill=(0, 0, 0))

    # Save
    montage.save(output_path)
    print(f"Saved 9-up montage to {output_path}")
    print(f"  Dimensions: {montage_width}×{montage_height}")
    print(f"  Cards: {len([p for p in card_paths[:9] if Path(p).exists()])}/9")


def main():
    parser = argparse.ArgumentParser(
        description="Create a 9-up montage of Lotería cards (3×3 grid)"
    )
    parser.add_argument(
        "--card-dir", type=str, default="final_composite",
        help="Directory containing card PNG files (default: final_composite)"
    )
    parser.add_argument(
        "-o", "--output", type=str, default="montage_9up.png",
        help="Output file (default: montage_9up.png)"
    )
    parser.add_argument(
        "--background-color", type=str, default="cream",
        help="Background color: 'white', 'cream', or hex '#RRGGBB' (default: cream)"
    )
    parser.add_argument(
        "-T", "--tabla", type=int, default=1,
        help="Tabla number for footer (default: 1)"
    )
    parser.add_argument(
        "-V", "--version", type=str, default="1.0",
        help="Baraja version for footer (default: 1.0)"
    )
    parser.add_argument(
        "-N", "--cards", type=int, default=56,
        help="Number of cards for footer (default: 56)"
    )
    parser.add_argument(
        "-R", "--run-id", type=str, default="0",
        help="Run ID/seed for footer (default: 0)"
    )
    parser.add_argument(
        "--first-card", type=int, default=1,
        help="First card number to include (default: 1, so cards 01-09). Ignored if --card-list is provided."
    )
    parser.add_argument(
        "--card-list", type=str, default=None,
        help="Comma-separated card numbers (e.g., '1,2,3,4,5,6,7,8,9'). Overrides --first-card."
    )
    parser.add_argument(
        "--mode", type=str, choices=["card", "debug", "tabla"], default="debug",
        help="Footer mode: 'card'=no footer, 'debug'=full metadata, 'tabla'=table number + copyright only"
    )
    parser.add_argument(
        "--spacing", type=int, default=20,
        help="Gap between cards in pixels (default: 20; use 0 for cutting)"
    )
    parser.add_argument(
        "--letter", action="store_true",
        help="Center the grid on a 300 DPI US Letter page (2550x3300); requires --mode card"
    )

    args = parser.parse_args()
    if args.letter and args.mode != "card":
        parser.error("--letter requires --mode card")

    # Build card paths
    card_dir = Path(args.card_dir)
    if not card_dir.exists():
        print(f"Error: {card_dir} not found")
        return

    card_paths = []

    # Determine which card numbers to load
    if args.card_list:
        # Explicit card numbers
        card_numbers = [int(x.strip()) for x in args.card_list.split(",")]
    else:
        # Sequential range
        card_numbers = list(range(args.first_card, args.first_card + 9))

    for card_num in card_numbers:
        # Find matching card file (handles _el_*, _la_* naming)
        matching = list(card_dir.glob(f"{card_num:02d}_*.png"))
        if matching:
            card_paths.append(str(matching[0]))
        else:
            print(f"Warning: No card found for #{card_num:02d}")

    if not card_paths:
        print("No cards found!")
        return

    create_montage_9up(
        card_paths,
        args.background_color,
        args.output,
        args.tabla,
        args.version,
        args.cards,
        args.run_id,
        args.mode,
        args.spacing,
        args.letter,
    )


if __name__ == "__main__":
    main()

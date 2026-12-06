
## Menu extension (Dec 2026)
- Menu is DB-backed (menu_items, seeded idempotently from backend/menu_seed.py, 100 items, 7 categories, Ice Cream subcategories Scoop & Slice / Cup).
- Admin UI at /admin using shared ADMIN_KEY (backend/.env); no user login (user skipped).

## Menu images (Dec 2026)
- 100 AI-generated food photos (512x512 WebP) in frontend/public/menu/<item-id>.webp; DB image=/menu/<id>.webp, assigned only where image was empty (one-time migration "default_menu_images"). Source map: scripts/img_map.txt. Card falls back to icon if an image fails.

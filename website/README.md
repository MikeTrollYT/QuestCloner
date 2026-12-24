# QuestCloner guide

Edit the React components in `src/` and both languages in [content.ts](src/content.ts). Put images and other static files in `public/`.

From this directory, use Node.js 24 and run `npm ci` followed by `npm run dev` for local preview.

Run `npm run build` to type-check the source and regenerate the entire [docs directory](../docs/) for GitHub Pages. Commit the source and generated files together. Manual edits to `docs/` will be replaced.

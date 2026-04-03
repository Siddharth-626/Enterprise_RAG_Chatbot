# Enterprise Knowledge Assistant Frontend

Production-ready Next.js 14 frontend for a FastAPI RAG backend.

## Tech Stack

- Next.js 14 (App Router)
- TypeScript
- TailwindCSS
- ShadCN-style UI components
- React Query (TanStack Query)

## Features

- Dashboard with document count, last upload, and search usage metrics
- Drag-and-drop multi-document upload
- Metadata tagging (`department`, `year`, `project`)
- Knowledge chat with streaming-friendly UX
- Markdown answers with clickable citations
- Feedback controls (`Helpful`, `Not Helpful`)
- Document management table with delete action

## Backend Endpoints Used

- `POST /upload-documents`
- `POST /ask`
- `POST /feedback`
- `GET /documents`
- `DELETE /documents/{id}`

## Project Structure

```text
app/
	dashboard/
	upload/
	chat/
	documents/

components/
	chat/
	dashboard/
	documents/
	layout/
	providers/
	ui/
	upload/

lib/
	api.ts
	hooks/
	utils.ts

types/
	api.ts
	chat.ts

styles/
```

## Setup

1. Install dependencies:

```bash
npm install
```

2. Configure environment:

```bash
cp .env.example .env.local
```

3. Update `.env.local` if needed:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

4. Run development server:

```bash
npm run dev
```

5. Open:

```text
http://localhost:3000
```

## Scripts

- `npm run dev` - Start development server
- `npm run build` - Create production build
- `npm run start` - Run production build
- `npm run lint` - Run ESLint
- `npm run typecheck` - Run TypeScript checks

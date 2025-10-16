# CASA ROM Chat Application

A Next.js chat bubble interface for interacting with the CASA ROM product catalog API.

## Features

- 🎯 Intelligent product search with vector embeddings
- 💬 Interactive chat bubble interface
- 📱 Responsive design with Tailwind CSS
- 🔍 Real-time product search and display
- 💰 Price formatting for Argentine Peso
- ⚡ Fast search results with hybrid scoring

## Prerequisites

- Node.js 18+ installed
- CASA ROM API server running (Flask app)
- MySQL database with product catalog

## Installation

1. Install dependencies:
```bash
npm install
```

2. Configure environment variables:
```bash
# Copy the example environment file
cp .env.local.example .env.local

# Edit the API URL to match your Flask server
NEXT_PUBLIC_API_URL=http://localhost:5001
```

## Development

Run the development server:

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Production Deployment

### Deploy to Vercel

1. Install Vercel CLI:
```bash
npm i -g vercel
```

2. Deploy:
```bash
vercel
```

3. Set environment variables in Vercel dashboard:
   - `NEXT_PUBLIC_API_URL`: Your production API URL

### Manual Deployment

1. Build the application:
```bash
npm run build
```

2. Start the production server:
```bash
npm start
```

## API Integration

The chat application integrates with the following CASA ROM API endpoints:

- `POST /api/catalog/search` - Product search with vector embeddings
- `POST /api/orders/parse` - Parse order text (future feature)

## Chat Features

- **Product Search**: Natural language search across 10,000+ products
- **Smart Results**: Hybrid scoring combining text and vector similarity
- **Product Details**: SKU, brand, category, material, measurements, and pricing
- **Responsive Design**: Works on desktop and mobile devices

## Customization

### Styling
The application uses Tailwind CSS. Modify styles in:
- `components/ChatBubble.tsx` - Chat interface styling
- `app/page.tsx` - Landing page styling
- `tailwind.config.js` - Global design tokens

### API Configuration
Update the API endpoints in `components/ChatBubble.tsx`:
```typescript
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5001'
```

## Troubleshooting

### Common Issues

1. **API Connection Failed**
   - Verify the Flask API is running
   - Check the `NEXT_PUBLIC_API_URL` environment variable
   - Ensure CORS is configured in the Flask app

2. **Search Not Working**
   - Verify the database connection in the Flask API
   - Check that embeddings are properly loaded
   - Review API logs for errors

3. **Build Errors**
   - Run `npm install` to ensure all dependencies are installed
   - Check for TypeScript errors with `npm run lint`

## Project Structure

```
chat-app/
├── app/
│   ├── layout.tsx          # Root layout
│   └── page.tsx            # Landing page
├── components/
│   └── ChatBubble.tsx      # Main chat interface
├── public/                 # Static assets
├── package.json           # Dependencies
├── tailwind.config.js     # Tailwind configuration
├── next.config.js         # Next.js configuration
└── vercel.json           # Vercel deployment config
```

## License

This project is part of the CASA ROM product catalog system.
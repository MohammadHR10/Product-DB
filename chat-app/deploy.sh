#!/bin/bash

# CASA ROM Chat App - Vercel Deployment Script

echo "🚀 Deploying CASA ROM Chat App to Vercel..."

cd "/Users/mohammad/Downloads/Product DB/chat-app"

# Install Vercel CLI if not installed
if ! command -v vercel &> /dev/null; then
    echo "Installing Vercel CLI..."
    npm install -g vercel
fi

echo "Starting deployment..."

# Run vercel deploy with automatic responses
vercel --yes --force --name casa-rom-chat

echo "✅ Deployment completed!"
echo ""
echo "📝 Next steps:"
echo "1. Update the API URL in Vercel dashboard"
echo "2. Deploy your Flask API to a cloud provider"
echo "3. Update environment variables in Vercel"
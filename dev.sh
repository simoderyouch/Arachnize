#!/bin/bash
set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}Starting Arachnize Development Environment${NC}"
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}🛑 Shutting down services...${NC}"
    # Kill background processes
    jobs -p | xargs -r kill 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

# Step 1: Start Docker services (Postgres + Redis)
echo -e "${GREEN}Starting Docker services ...${NC}"
#cd docker
#docker-compose up -d postgres redis
#cd ..

# Wait for services to be healthy
echo -e "${YELLOW}  Waiting for Postgres and Redis to be ready...${NC}"
sleep 5

# Check if services are healthy
if ! docker-compose -f docker/docker-compose.yml ps | grep -q "healthy"; then
    echo -e "${YELLOW}⚠️  Waiting additional time for services to become healthy...${NC}"
    sleep 10
fi

echo -e "${GREEN} Docker services are ready${NC}"
echo ""

# Step 2: Setup and start Backend
echo -e "${GREEN} Setting up Backend...${NC}"
cd backend

# Create venv if it doesn't exist
if [ ! -d ".venv" ]; then
    echo -e "${YELLOW}📦 Creating Python virtual environment...${NC}"
    python3 -m venv .venv
fi

# Activate venv
source .venv/bin/activate

# Install dependencies
# echo -e "${YELLOW} Installing Python dependencies...${NC}"
# pip install -q --upgrade pip
# pip install -q -r requirements.txt

# Install Playwright browsers
# echo -e "${YELLOW} Installing Playwright browsers...${NC}"
# playwright install chromium || echo -e "${YELLOW}⚠️  Playwright install may require additional setup${NC}"

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}  No .env file found in backend/. Creating from example...${NC}"
    cat > .env << 'EOF'
DATABASE_URL=postgresql://postgres:password@localhost:5432/arachnize
REDIS_HOST=localhost
REDIS_PORT=6379
SECRET_KEY=dev-secret-key-change-in-production
CLERK_SECRET_KEY=your-clerk-secret-key
EOF
    echo -e "${YELLOW}  Please update backend/.env with your actual credentials${NC}"
fi

# Run migrations
# echo -e "${YELLOW} Running database migrations...${NC}"
# alembic upgrade head 2>/dev/null || echo -e "${YELLOW}⚠️  Migrations may need manual setup${NC}"

# Start backend server
echo -e "${GREEN} Starting FastAPI backend on http://localhost:8000${NC}"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

cd ..
echo ""

# Step 3: Setup and start Frontend
echo -e "${GREEN}  Setting up Frontend...${NC}"
cd frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}📦 Installing Node dependencies...${NC}"
    npm install --force
fi

# Check if .env.local exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW} No .env.local file found in frontend/. Creating from example...${NC}"
    cat > .env.local << 'EOF'
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=your-clerk-publishable-key
CLERK_SECRET_KEY=your-clerk-secret-key
EOF
    echo -e "${YELLOW}  Please update frontend/.env.local with your actual Clerk credentials${NC}"
fi

# Start frontend server
echo -e "${GREEN} Starting Next.js frontend on http://localhost:3000${NC}"
npm run dev &
FRONTEND_PID=$!

cd ..
echo ""

# Display status
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN} Development environment is ready!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${BLUE} Services:${NC}"
echo -e "   Frontend:  ${GREEN}http://localhost:3000${NC}"
echo -e "   Backend:   ${GREEN}http://localhost:8000${NC}"
echo -e "   API Docs:  ${GREEN}http://localhost:8000/docs${NC}"
echo -e "   Postgres:  ${GREEN}localhost:5432${NC}"
echo -e "   Redis:     ${GREEN}localhost:6379${NC}"
echo ""
echo -e "${YELLOW} Tips:${NC}"
echo -e "   - Backend logs: Check the terminal output above"
echo -e "   - Frontend logs: Check the terminal output above"
echo -e "   - Stop all: Press ${RED}Ctrl+C${NC}"
echo -e "   - View Docker logs: ${BLUE}docker-compose -f docker/docker-compose.yml logs -f${NC}"
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop all services${NC}"
echo ""

# Wait for all background jobs
wait

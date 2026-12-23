# Docker Commands

# Build and start frontend and backend
sudo docker compose --env-file backend/.env -f compose.prod.yaml up -d --build frontend backend

# Stop and remove containers and networks
sudo docker compose --env-file backend/.env -f compose.prod.yaml down

# Check container status
sudo docker compose --env-file backend/.env -f compose.prod.yaml ps
Set-Location 'e:\code\aeternova'
docker compose -f docker-compose.test.yml config *> e:\code\aeternova\docker-config-output.txt
docker compose -f docker-compose.test.yml --env-file .env.test up -d *> e:\code\aeternova\docker-up-output.txt

# FASE 3: Guia de Despliegue en VPS (Cloud Scalability)

## Resumen Ejecutivo

Este documento describe como desplegar el bot de trading en un VPS (Servidor Privado Virtual) con:
- Contenerizacion Docker para portabilidad
- API REST separada del frontend
- Health checks y monitoreo 24/7
- Configuracion segura y escalable

**Tiempo aproximado**: 30-45 minutos

---

## 1. Seleccionar un VPS

### Opciones recomendadas (costo: $5-15/mes):
- **DigitalOcean**: Droplet Ubuntu 22.04 (2GB RAM, 1vCPU)
- **Vultr**: Cloud Compute Ubuntu 22.04 (2GB RAM)
- **Linode**: Nanode 1GB (suficiente para testing)
- **Contabo**: VPS 4GB (muy económico)

### Requisitos minimos:
- CPU: 1-2 cores
- RAM: 2GB (minimo)
- Almacenamiento: 20GB SSD
- SO: Ubuntu 22.04 LTS (recomendado)
- Ancho de banda: Sin límite (o muy alto)

---

## 2. Preparar el VPS

### 2.1 Conectar por SSH

```bash
ssh root@tu_ip_vps
```

### 2.2 Actualizar el sistema

```bash
apt-get update && apt-get upgrade -y
apt-get install -y curl wget git vim
```

### 2.3 Crear usuario no-root

```bash
adduser tradingbot
usermod -aG sudo tradingbot
su - tradingbot
```

### 2.4 Instalar Docker

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Permitir que tradingbot use docker sin sudo
sudo usermod -aG docker tradingbot
newgrp docker
```

Verificar Docker:
```bash
docker --version
docker run hello-world
```

### 2.5 Instalar Docker Compose

```bash
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

---

## 3. Descargar el Codigo del Bot

```bash
# Opcion 1: Clonar desde Git
git clone https://github.com/tu_usuario/nombre_repo.git ~/trading-bot
cd ~/trading-bot

# Opcion 2: Copiar archivos (scp)
# scp -r ./tu_carpeta_local tradingbot@tu_ip_vps:~/trading-bot
```

---

## 4. Configurar Variables de Entorno

### 4.1 Crear archivo .env

```bash
cat > .env << 'EOF'
# Flask
FLASK_ENV=production
FLASK_APP=main.py

# Database
DATABASE_PATH=/app/data/trading_signals.db

# Broker
BROKER_USERNAME=tu_usuario
BROKER_PASSWORD=tu_contraseña

# Logging
LOG_LEVEL=INFO

# PostgreSQL (opcional, para escalabilidad)
DB_PASSWORD=contraseña_postgresql_segura
DB_USER=tradingbot

# Redis (opcional, para cache)
REDIS_PASSWORD=contraseña_redis_segura

# API
API_HOST=0.0.0.0
API_PORT=5000

# Security
SECRET_KEY=tu_clave_secreta_larga_y_aleatoria
EOF

chmod 600 .env
```

### 4.2 Crear config.json

Si aun no existe:

```bash
cp config.example.json config.json
nano config.json
# Edita con tus parametros (capital, riesgo, etc.)
```

---

## 5. Construir la Imagen Docker

```bash
cd ~/trading-bot

# Construccion de la imagen
docker build -t trading-bot:latest .

# Verificar que se construyo correctamente
docker images | grep trading-bot
```

Si hay errores, revisar los logs:
```bash
docker build --no-cache -t trading-bot:latest . 2>&1 | tail -20
```

---

## 6. Ejecutar con Docker Compose

### 6.1 Iniciar los servicios

```bash
# Ver estado
docker-compose up -d

# Ver logs
docker-compose logs -f trading-bot

# Verificar que todo esta corriendo
docker-compose ps
```

Output esperado:
```
NAME                 STATUS           PORTS
trading-bot-app      Up 2 minutes      0.0.0.0:5000->5000/tcp
trading-bot-db       Up 2 minutes      5432/tcp
trading-bot-cache    Up 2 minutes      6379/tcp
```

### 6.2 Verificar health checks

```bash
# Health check basico
curl http://localhost:5000/health

# Readiness check
curl http://localhost:5000/health/ready

# Liveness check
curl http://localhost:5000/health/live

# Info del API
curl http://localhost:5000/info
```

Respuesta esperada:
```json
{
  "status": "ok",
  "timestamp": "2024-12-03T10:30:45.123456",
  "metrics": {
    "cpu": {"percent": 15.2, "status": "healthy"},
    "memory": {"percent": 45.3, "status": "healthy"},
    "disk": {"percent": 25.0, "status": "healthy"}
  }
}
```

---

## 7. Configurar Acceso Remoto Seguro

### 7.1 Firewall (UFW)

```bash
sudo ufw enable
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Permitir SSH
sudo ufw allow 22/tcp

# Permitir API (solo si es necesario desde otros servidores)
sudo ufw allow 5000/tcp

# Permitir Postgres (solo desde localhost)
# sudo ufw allow from 127.0.0.1 to any port 5432

# Verificar
sudo ufw status
```

### 7.2 Nginx como Reverse Proxy (Recomendado)

Instalar Nginx:
```bash
sudo apt-get install -y nginx
```

Crear configuracion:
```bash
sudo tee /etc/nginx/sites-available/trading-bot > /dev/null << 'EOF'
upstream trading_bot_api {
    server localhost:5000;
}

server {
    listen 80;
    server_name _;  # Cambiar por tu dominio cuando lo tengas

    client_max_body_size 10M;

    location / {
        proxy_pass http://trading_bot_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeout settings
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    location /health {
        access_log off;
        proxy_pass http://trading_bot_api;
    }
}
EOF

# Habilitar sitio
sudo ln -s /etc/nginx/sites-available/trading-bot /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default

# Verificar configuracion
sudo nginx -t

# Reiniciar Nginx
sudo systemctl restart nginx
sudo systemctl enable nginx
```

Acceder a traves de Nginx:
```bash
curl http://localhost/health
curl http://localhost/info
```

---

## 8. Configurar SSL (HTTPS) - Opcional pero Recomendado

### 8.1 Usar Let's Encrypt con Certbot

```bash
sudo apt-get install -y certbot python3-certbot-nginx

# Generar certificado (reemplaza ejemplo.com por tu dominio)
sudo certbot certonly --nginx -d ejemplo.com

# Auto-renewal
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

### 8.2 Actualizar Nginx para HTTPS

```bash
sudo tee /etc/nginx/sites-available/trading-bot > /dev/null << 'EOF'
upstream trading_bot_api {
    server localhost:5000;
}

server {
    listen 80;
    server_name ejemplo.com www.ejemplo.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name ejemplo.com www.ejemplo.com;

    ssl_certificate /etc/letsencrypt/live/ejemplo.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/ejemplo.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location / {
        proxy_pass http://trading_bot_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

sudo nginx -t
sudo systemctl restart nginx
```

---

## 9. Monitoreo y Logs

### 9.1 Ver logs en tiempo real

```bash
# Logs del bot
docker-compose logs -f trading-bot

# Logs de la BD
docker-compose logs -f postgres-db

# Logs de Redis
docker-compose logs -f redis-cache

# Todos los logs
docker-compose logs -f
```

### 9.2 Prometheus + Grafana (Opcional)

Acceder a Grafana:
```bash
# IP:3000 (configurada en docker-compose.yml)
curl http://localhost:3000
# Usuario: admin
# Contraseña: contraseña_grafana_aqui
```

### 9.3 Monitoreo basico del sistema

```bash
# CPU, memoria, procesos
htop

# Disk usage
df -h
du -sh ~/trading-bot

# Network connections
netstat -tulpn | grep LISTEN
```

---

## 10. Backup y Recuperacion

### 10.1 Backup de datos

```bash
# Backup diario de la BD
docker-compose exec -T postgres-db pg_dump -U tradingbot trading_bot > ~/backups/trading_bot_$(date +%Y%m%d_%H%M%S).sql

# Backup del archivo de configuracion
cp config.json ~/backups/config_backup_$(date +%Y%m%d_%H%M%S).json
```

### 10.2 Script de backup automatico

```bash
cat > ~/backup_bot.sh << 'EOF'
#!/bin/bash

BACKUP_DIR="/home/tradingbot/backups"
RETENTION_DAYS=30

mkdir -p $BACKUP_DIR

# Backup DB
docker-compose -f ~/trading-bot/docker-compose.yml exec -T postgres-db pg_dump -U tradingbot trading_bot > "$BACKUP_DIR/trading_bot_$(date +%Y%m%d_%H%M%S).sql"

# Backup config
cp ~/trading-bot/config.json "$BACKUP_DIR/config_$(date +%Y%m%d_%H%M%S).json"

# Limpiar backups antiguos
find $BACKUP_DIR -name "*.sql" -mtime +$RETENTION_DAYS -delete
find $BACKUP_DIR -name "*.json" -mtime +$RETENTION_DAYS -delete

echo "Backup completado: $(date)" >> ~/logs/backup.log
EOF

chmod +x ~/backup_bot.sh

# Añadir a cron (corre cada dia a las 2 AM)
(crontab -l 2>/dev/null; echo "0 2 * * * /home/tradingbot/backup_bot.sh") | crontab -
```

---

## 11. Verificacion Final

### Checklist de deployment

- [ ] SSH conexion establecida
- [ ] Docker y Docker Compose instalados
- [ ] Codigo del bot clonado/copiado
- [ ] .env configurado
- [ ] Imagen Docker construida sin errores
- [ ] Servicios corriendo (docker-compose ps)
- [ ] Health checks retornando 200 OK
- [ ] API accesible en puerto 5000
- [ ] Nginx configurado y redirigiendo
- [ ] Firewall habilitado y permitiendo puertos necesarios
- [ ] SSL/HTTPS configurado (opcional)
- [ ] Logs visibles y sin errores
- [ ] Backup script funcionando

---

## 12. Troubleshooting

### El bot no arranca

```bash
# Ver error especifico
docker-compose logs trading-bot --tail=50

# Reintentar construccion
docker-compose build --no-cache

# Restart
docker-compose restart trading-bot
```

### Errores de conexion a broker

```bash
# Verificar config.json
cat config.json | grep broker

# Ver si el puerto esta abierto
nc -zv broker.example.com 443

# Revisar logs
docker-compose logs trading-bot | grep -i broker
```

### Memoria insuficiente

```bash
# Ver uso de memoria
docker stats

# Limitar memoria (editar docker-compose.yml)
# Bajo el servicio trading-bot:
#   deploy:
#     resources:
#       limits:
#         memory: 1G

docker-compose up -d
```

### Base de datos corrupta

```bash
# Resetear BD
docker-compose down
docker volume rm trading-bot_postgres-data
docker-compose up -d
```

---

## 13. Proximos Pasos

1. **Fase 1**: Implementar TradeExecutor y modos de operacion
2. **Monitoreo**: Configurar alertas en Grafana
3. **SSL**: Obtener dominio y certificado Let's Encrypt
4. **Escala**: Considerar usar Kubernetes en el futuro

---

## Comandos Rapidos

```bash
# Ver estado
docker-compose ps

# Logs
docker-compose logs -f trading-bot

# Parar
docker-compose stop

# Iniciar
docker-compose start

# Reiniciar
docker-compose restart

# Recrear
docker-compose up -d --force-recreate

# Limpiar
docker-compose down -v  # Elimina volumenes!

# Health check
curl http://localhost:5000/health | python -m json.tool
```

---

Generated: 2024-12-03
Fase: 3 - Cloud Scalability
Version: 1.0

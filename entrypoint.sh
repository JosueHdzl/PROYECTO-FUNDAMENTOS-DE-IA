#!/bin/sh
set -e

DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-3306}"

echo "[INSC-IA] Esperando conexion con MySQL en ${DB_HOST}:${DB_PORT}..."
while ! nc -z "$DB_HOST" "$DB_PORT"; do
  sleep 1
done
echo "[INSC-IA] Base de datos MySQL disponible."

mkdir -p /app/media/originales /app/media/enderezados /app/media/auditados_xai /app/media/rostros /app/media/selfies /app/media/qrs /app/ml_models /app/training/resultados /app/certs

if [ ! -f /app/certs/server.crt ] || [ ! -f /app/certs/server.key ]; then
  echo "[INSC-IA] Generando certificado SSL local para camara WebRTC en dispositivos moviles..."
  openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /app/certs/server.key \
    -out /app/certs/server.crt \
    -subj "/C=MX/ST=Nuevo Leon/L=Santa Catarina/O=Universidad/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP:192.168.38.140"
fi

echo "[INSC-IA] Ejecutando migraciones de esquema..."
python manage.py makemigrations aspirantes --noinput
python manage.py makemigrations --noinput
python manage.py migrate --noinput

echo "[INSC-IA] Recolectando archivos estaticos..."
python manage.py collectstatic --noinput || true

echo "[INSC-IA] Iniciando servidor HTTPS en 0.0.0.0:8443 (WebRTC Camara Movil) y HTTP en 0.0.0.0:8000..."
gunicorn config.wsgi:application \
  --bind 0.0.0.0:8443 \
  --certfile /app/certs/server.crt \
  --keyfile /app/certs/server.key \
  --workers 2 \
  --timeout 180 \
  --reload &

exec python manage.py runserver 0.0.0.0:8000

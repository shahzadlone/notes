#!/usr/bin/env bash
set -euo pipefail
[[ $(hostname) = cube10-origin || $(hostname) = cube10-new || $(hostname) = cube10-sourcepilot ]]; [[ $PWD = /root/cube10/inputs && $(id -u) = 0 ]]
base=/root/cube10; evidence=$base/evidence; stage=$base/template-build; mkdir -m 700 "$stage"; for f in omp seed.bundle guest.py models.yml; do ln "$PWD/$f" "$stage/$f"; done
basepin=$(cat ubuntu.pin); [[ $basepin = 127.0.0.1:25010/cube10/ubuntu@sha256:* ]]; cd "$stage"
# Seed HTTPS apt with Mozilla's distro-distributed public roots, not a user's or lab mkcert CA.
cat /usr/share/ca-certificates/mozilla/*.crt > distro-roots.crt
chmod 0644 distro-roots.crt
cat > Dockerfile <<EOF
FROM $basepin
COPY distro-roots.crt /etc/ssl/certs/ca-certificates.crt
RUN sed -i -E 's@http://([^ ]*ubuntu.com)@https://\\1@g' /etc/apt/sources.list.d/ubuntu.sources && apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git python3 ca-certificates && useradd -u 15001 -m -s /bin/bash bench && mkdir -p /opt/cube10/health && printf 'healthy' >/opt/cube10/health/ready
COPY omp /usr/local/bin/omp
COPY seed.bundle guest.py models.yml /opt/cube10/
RUN chmod 0755 /usr/local/bin/omp && chmod 0644 /opt/cube10/seed.bundle /opt/cube10/guest.py /opt/cube10/models.yml
USER 15001:15001
CMD ["python3","-m","http.server","49999","--directory","/opt/cube10/health"]
EOF
# Use plain HTTP only on the *outer node's loopback*. No push outside the VM.
docker build --tag 127.0.0.1:25010/cube10/agent:v1 .; docker push 127.0.0.1:25010/cube10/agent:v1; docker image inspect --format '{{.Id}} {{json .RepoDigests}}' 127.0.0.1:25010/cube10/agent:v1 | tee "$evidence/agent-image.txt"
cubemastercli tpl create-from-image --detach --image http://127.0.0.1:25010/cube10/agent:v1 --cpu 1000 --memory 640 --writable-layer-size 1Gi --expose-port 49999 --probe 49999 --probe-path /ready --user 15001:15001 --with-cube-ca=false 2>&1 | tee "$evidence/template-create.log"
job=$(sed -nE 's/.*job_id: *([a-zA-Z0-9-]+)$/\1/p' "$evidence/template-create.log"); [[ $job =~ ^[a-zA-Z0-9-]+$ ]]; timeout 1000 cubemastercli tpl watch --job-id "$job" 2>&1 | tee "$evidence/template-watch.log"
template=$(sed -nE 's/.*template_id: *(tpl-[a-zA-Z0-9-]+)$/\1/p' "$evidence/template-create.log" | head -1); [[ $template =~ ^tpl-[a-zA-Z0-9-]+$ ]]; cubemastercli tpl info "$template" --json > "$evidence/template.json"; printf '%s\n' "$template" > "$base/template-id"; docker image ls --digests --format '{{.Repository}}:{{.Tag}} {{.Digest}}' > "$evidence/images.txt"

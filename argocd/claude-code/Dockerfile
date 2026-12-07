FROM node:24-trixie-slim@sha256:83079001d4ca6bf276035aa1c7b819b9542fc87a858a4fdc52ccc014bbf92143

# nextcloudcmd for the sync containers (ADR 0038).
RUN apt-get update \
    && apt-get install --no-install-recommends -y ca-certificates nextcloud-desktop-cmd \
    && rm -rf /var/lib/apt/lists/*

# Every bump repeats ADR 0038's refusal tests before it rolls out: see README.md.
# renovate: datasource=npm depName=@anthropic-ai/claude-code
ARG CLAUDE_CODE_VERSION=2.1.336
RUN npm install --global --no-audit --no-fund "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \
    && npm cache clean --force

COPY --chmod=0755 entrypoint.sh /usr/local/bin/entrypoint.sh

# The version comes from the image, never from a self-update at runtime.
ENV DISABLE_AUTOUPDATER=1 \
    HOME=/home/node

# The node image's own user (trivy DS-0002).
USER 1000:1000

# No HEALTHCHECK: Kubernetes ignores it; DS-0026 is ignored in .trivyignore.yaml.
ENTRYPOINT ["entrypoint.sh"]
CMD ["claude", "--version"]

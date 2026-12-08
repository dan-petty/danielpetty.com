#!/usr/bin/env bash
# Runs Prometheus alert unit tests for all services in danielpetty.com.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
promtool test rules \
  "$root/k8s/event-stream/alerts_test.yaml" \
  "$root/k8s/pixelfed/alerts_test.yaml"

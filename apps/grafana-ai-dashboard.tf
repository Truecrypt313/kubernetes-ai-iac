# Reuse the existing Grafana dashboard sidecar and Prometheus datasource.
# No Helm release update, Grafana API credentials or new permissions are needed.
resource "kubernetes_config_map_v1" "grafana_ai_dashboard" {
  metadata {
    name      = "grafana-ai-infrastructure-dashboard"
    namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
    labels = {
      grafana_dashboard = "1"
    }
  }

  data = {
    "ai-infrastructure.json" = file("${path.module}/../dashboards/ai-infrastructure.json")
  }

  lifecycle {
    precondition {
      condition     = jsondecode(file("${path.module}/../dashboards/ai-infrastructure.json")).uid == "ai-infrastructure"
      error_message = "Preserve the stable AI Infrastructure dashboard UID."
    }
  }

  depends_on = [helm_release.monitoring]
}

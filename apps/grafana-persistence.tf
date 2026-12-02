# Prepare storage independently of Helm; mounting and migration require a later phase.
resource "kubernetes_persistent_volume_claim_v1" "grafana_data" {
  metadata {
    name      = "grafana-data"
    namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
  }

  # The standard class binds only when a consumer is scheduled.
  wait_until_bound = false

  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = "standard"

    resources {
      requests = { storage = "10Gi" }
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}

variable "open_webui_credentials" {
  description = "Persistent local credentials, supplied through an ignored 0600 tfvars file. Never rotate the secret key implicitly."
  type = object({
    admin_email    = string
    admin_password = string
    secret_key     = string
  })
  sensitive = true
  ephemeral = true
  nullable  = false

  validation {
    condition = (
      can(regex("^[^[:space:]@]+@[^[:space:]@]+\\.[^[:space:]@]+$", var.open_webui_credentials.admin_email)) &&
      can(regex("^[[:graph:]]{24,72}$", var.open_webui_credentials.admin_password)) &&
      can(regex("^[a-f0-9]{64}$", var.open_webui_credentials.secret_key))
    )
    error_message = "Supply an admin email, a 24–72 character ASCII password and a random 32-byte secret key encoded as 64 lowercase hex characters."
  }
}

resource "kubernetes_secret_v1" "open_webui" {
  metadata {
    name      = "open-webui-credentials"
    namespace = kubernetes_namespace_v1.ai.metadata[0].name
  }

  type      = "Opaque"
  immutable = true
  data_wo = {
    WEBUI_ADMIN_EMAIL    = var.open_webui_credentials.admin_email
    WEBUI_ADMIN_PASSWORD = var.open_webui_credentials.admin_password
    WEBUI_SECRET_KEY     = var.open_webui_credentials.secret_key
  }
  data_wo_revision = 1

  lifecycle {
    prevent_destroy = true
  }
}

resource "kubernetes_persistent_volume_claim_v1" "open_webui" {
  metadata {
    name      = "open-webui-data"
    namespace = kubernetes_namespace_v1.ai.metadata[0].name
  }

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

resource "kubernetes_deployment_v1" "open_webui" {
  metadata {
    name      = "open-webui"
    namespace = kubernetes_namespace_v1.ai.metadata[0].name
  }

  spec {
    replicas                  = 1
    progress_deadline_seconds = 1200

    strategy {
      type = "Recreate"
    }

    selector {
      match_labels = { app = "open-webui" }
    }

    template {
      metadata {
        labels = { app = "open-webui" }
      }

      spec {
        automount_service_account_token = false
        enable_service_links            = false

        container {
          name = "open-webui"
          # Stable v0.13.5; OCI index digest verified against GHCR on 2026-11-29.
          image             = "ghcr.io/open-webui/open-webui:v0.13.5@sha256:e0dc5a8bf5c71cadf339d1e7b9408b357da75fb2854f82cad57a1609fadf2a22"
          image_pull_policy = "IfNotPresent"

          port {
            name           = "http"
            container_port = 8080
          }

          dynamic "env" {
            for_each = {
              WEBUI_AUTH                  = "true"
              ENABLE_SIGNUP               = "false"
              ENABLE_INITIAL_ADMIN_SIGNUP = "false"
              DEFAULT_USER_ROLE           = "pending"
              # Reapply the declared settings after restarts, ignoring DB overrides.
              ENABLE_PERSISTENT_CONFIG      = "false"
              ENABLE_OLLAMA_API             = "true"
              OLLAMA_BASE_URL               = "http://ollama.ai.svc.cluster.local:11434"
              ENABLE_OPENAI_API             = "false"
              ENABLE_OPENAI_API_PASSTHROUGH = "false"
              OFFLINE_MODE                  = "true"
              DO_NOT_TRACK                  = "true"
              ANONYMIZED_TELEMETRY          = "false"
              SCARF_NO_ANALYTICS            = "true"
            }

            content {
              name  = env.key
              value = env.value
            }
          }

          dynamic "env" {
            for_each = toset(["WEBUI_ADMIN_EMAIL", "WEBUI_ADMIN_PASSWORD", "WEBUI_SECRET_KEY"])

            content {
              name = env.value
              value_from {
                secret_key_ref {
                  name = kubernetes_secret_v1.open_webui.metadata[0].name
                  key  = env.value
                }
              }
            }
          }

          resources {
            requests = { cpu = "500m", memory = "1Gi" }
            limits   = { cpu = "2", memory = "2Gi" }
          }

          startup_probe {
            http_get {
              path = "/ready"
              port = "http"
            }
            period_seconds    = 10
            timeout_seconds   = 5
            failure_threshold = 90
          }

          readiness_probe {
            http_get {
              path = "/ready"
              port = "http"
            }
            period_seconds    = 10
            timeout_seconds   = 5
            failure_threshold = 3
          }

          security_context {
            allow_privilege_escalation = false
            capabilities {
              drop = ["ALL"]
            }
          }

          volume_mount {
            name       = "data"
            mount_path = "/app/backend/data"
          }
        }

        volume {
          name = "data"
          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim_v1.open_webui.metadata[0].name
          }
        }
      }
    }
  }

  timeouts {
    create = "25m"
    update = "25m"
  }
}

resource "kubernetes_service_v1" "open_webui" {
  metadata {
    name      = "open-webui"
    namespace = kubernetes_namespace_v1.ai.metadata[0].name
  }

  spec {
    type     = "ClusterIP"
    selector = { app = "open-webui" }

    port {
      name        = "http"
      port        = 8080
      target_port = "http"
    }
  }
}

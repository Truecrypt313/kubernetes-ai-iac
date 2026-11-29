variable "enable_ai_network_policies" {
  description = "Enable only after the existing CNI passes the documented deny/allow test. No CNI is installed or replaced."
  type        = bool
  default     = false
}

resource "kubernetes_network_policy_v1" "open_webui" {
  count = var.enable_ai_network_policies ? 1 : 0
  metadata {
    name      = "open-webui-isolation"
    namespace = kubernetes_namespace_v1.ai.metadata[0].name
  }
  spec {
    pod_selector { match_labels = { app = "open-webui" } }
    policy_types = ["Ingress", "Egress"]
    ingress {
      from {
        namespace_selector { match_labels = { "kubernetes.io/metadata.name" = "web" } }
        pod_selector { match_labels = { "app.kubernetes.io/name" = "traefik" } }
      }
      ports {
        protocol = "TCP"
        port     = "8080"
      }
    }
    egress {
      to {
        pod_selector { match_labels = { app = "ollama" } }
      }
      ports {
        protocol = "TCP"
        port     = "11434"
      }
    }
    egress {
      to {
        namespace_selector { match_labels = { "kubernetes.io/metadata.name" = "kube-system" } }
        pod_selector { match_labels = { "k8s-app" = "kube-dns" } }
      }
      ports {
        protocol = "UDP"
        port     = "53"
      }
      ports {
        protocol = "TCP"
        port     = "53"
      }
    }
  }
}

resource "kubernetes_network_policy_v1" "ollama" {
  count = var.enable_ai_network_policies ? 1 : 0
  metadata {
    name      = "ollama-isolation"
    namespace = kubernetes_namespace_v1.ai.metadata[0].name
  }
  spec {
    pod_selector { match_labels = { app = "ollama" } }
    policy_types = ["Ingress", "Egress"]
    ingress {
      from {
        pod_selector { match_labels = { app = "open-webui" } }
      }
      from {
        pod_selector {
          match_expressions {
            key      = "batch.kubernetes.io/job-name"
            operator = "In"
            values   = [for model in sort(tolist(var.models)) : "pull-${substr(sha256(model), 0, 12)}"]
          }
        }
      }
      ports {
        protocol = "TCP"
        port     = "11434"
      }
    }
    egress {
      to {
        namespace_selector { match_labels = { "kubernetes.io/metadata.name" = "kube-system" } }
        pod_selector { match_labels = { "k8s-app" = "kube-dns" } }
      }
      ports {
        protocol = "UDP"
        port     = "53"
      }
      ports {
        protocol = "TCP"
        port     = "53"
      }
    }
    # Ollama needs HTTPS egress for explicitly requested model pulls.
    egress {
      to {
        ip_block {
          cidr = "0.0.0.0/0"
          except = [
            "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
            "127.0.0.0/8", "169.254.0.0/16", "100.64.0.0/10"
          ]
        }
      }
      ports {
        protocol = "TCP"
        port     = "443"
      }
    }
  }
}

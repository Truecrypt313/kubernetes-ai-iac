# Existing staging/production certificates and HTTPS ingress are deployed.
# Cloudflare Access, DNS and tunnel publication are defined separately.
locals {
  grafana_hostname = "grafana.motion1.de"
}

resource "kubernetes_secret_v1" "grafana_dns01" {
  metadata {
    name      = "grafana-dns01-token"
    namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
  }

  type             = "Opaque"
  data_wo          = { "api-token" = var.cloudflare_dns01_api_token }
  data_wo_revision = 1 # New Secret; existing web/ai Secret revisions stay unchanged.
}

resource "kubernetes_manifest" "grafana_staging_issuer" {
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Issuer"
    metadata = {
      name      = "grafana-letsencrypt-staging"
      namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
    }
    spec = {
      acme = {
        server              = "https://acme-staging-v02.api.letsencrypt.org/directory"
        email               = var.acme_email
        privateKeySecretRef = { name = "grafana-staging-account" }
        solvers = [{
          selector = { dnsNames = [local.grafana_hostname] }
          dns01 = { cloudflare = { apiTokenSecretRef = {
            name = kubernetes_secret_v1.grafana_dns01.metadata[0].name
            key  = "api-token"
          } } }
        }]
      }
    }
  }
  depends_on = [helm_release.cert_manager]
}

resource "kubernetes_manifest" "grafana_staging_certificate" {
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Certificate"
    metadata = {
      name      = "grafana-staging"
      namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
    }
    spec = {
      dnsNames   = [local.grafana_hostname]
      secretName = "grafana-staging-tls"
      issuerRef = {
        name = kubernetes_manifest.grafana_staging_issuer.manifest.metadata.name
        kind = "Issuer"
      }
    }
  }

  wait {
    condition {
      type   = "Ready"
      status = "True"
    }
  }
  timeouts { create = "15m" }
}

resource "kubernetes_manifest" "grafana_production_issuer" {
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Issuer"
    metadata = {
      name      = "grafana-letsencrypt-production"
      namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
    }
    spec = {
      acme = {
        server              = "https://acme-v02.api.letsencrypt.org/directory"
        email               = var.acme_email
        privateKeySecretRef = { name = "grafana-production-account" }
        solvers = [{
          selector = { dnsNames = [local.grafana_hostname] }
          dns01 = { cloudflare = { apiTokenSecretRef = {
            name = kubernetes_secret_v1.grafana_dns01.metadata[0].name
            key  = "api-token"
          } } }
        }]
      }
    }
  }
  depends_on = [kubernetes_manifest.grafana_staging_certificate]
}

resource "kubernetes_manifest" "grafana_production_certificate" {
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Certificate"
    metadata = {
      name      = "grafana-production"
      namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
    }
    spec = {
      dnsNames   = [local.grafana_hostname]
      secretName = "grafana-production-tls"
      issuerRef = {
        name = kubernetes_manifest.grafana_production_issuer.manifest.metadata.name
        kind = "Issuer"
      }
    }
  }

  wait {
    condition {
      type   = "Ready"
      status = "True"
    }
  }
  timeouts { create = "15m" }
}

resource "kubernetes_ingress_v1" "grafana_https" {
  metadata {
    name      = "grafana-https"
    namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
    annotations = {
      "traefik.ingress.kubernetes.io/router.entrypoints" = "websecure"
      "traefik.ingress.kubernetes.io/router.tls"         = "true"
    }
  }

  spec {
    ingress_class_name = helm_release.traefik.name
    tls {
      hosts       = [local.grafana_hostname]
      secret_name = kubernetes_manifest.grafana_production_certificate.manifest.spec.secretName
    }
    rule {
      host = local.grafana_hostname
      http {
        path {
          path      = "/"
          path_type = "Prefix"
          backend {
            service {
              # Existing Helm-owned ClusterIP service; no Helm release update.
              name = "monitoring-grafana"
              port { number = 80 }
            }
          }
        }
      }
    }
  }
}

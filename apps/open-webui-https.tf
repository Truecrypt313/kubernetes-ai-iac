variable "open_webui_https_stage" {
  description = "staging: Access and staging certificate; production: add production certificate and private ingress; publish: add tunnel route and DNS. Each stage needs a separately reviewed plan."
  type        = string
  default     = "staging"

  validation {
    condition     = contains(["staging", "production", "publish"], var.open_webui_https_stage)
    error_message = "Use staging, production or publish."
  }
}

variable "open_webui_access_emails" {
  description = "Explicit Access allowlist, supplied locally. Currently only the existing Open WebUI administrator is authorized."
  type        = set(string)
  sensitive   = true
  nullable    = false

  validation {
    condition = length(var.open_webui_access_emails) == 1 && alltrue([
      for email in var.open_webui_access_emails : can(regex("^[^[:space:]@*]+@[^[:space:]@*]+\\.[^[:space:]@*]+$", email))
    ])
    error_message = "Supply exactly the authorized administrator's email; wildcards and domain-wide grants are forbidden."
  }
}

variable "open_webui_access_team_name" {
  description = "Existing Zero Trust team name (without .cloudflareaccess.com), supplied locally. Required to publish with connector-side JWT validation."
  type        = string
  default     = null

  validation {
    condition     = var.open_webui_access_team_name == null ? true : can(regex("^[a-z0-9][a-z0-9-]*$", var.open_webui_access_team_name))
    error_message = "Use only the team subdomain, without scheme or .cloudflareaccess.com."
  }
}

locals {
  open_webui_hostname   = "openweb.motion1.de"
  open_webui_production = contains(["production", "publish"], var.open_webui_https_stage)
}

# The AI namespace and service remain owned by ai/, never by this state.
data "kubernetes_namespace_v1" "open_webui" {
  metadata { name = "ai" }
}

data "kubernetes_service_v1" "open_webui" {
  metadata {
    name      = "open-webui"
    namespace = data.kubernetes_namespace_v1.open_webui.metadata[0].name
  }
}

# Built-in email PIN login; no external identity service or application SSO.
resource "cloudflare_zero_trust_access_identity_provider" "open_webui_pin" {
  account_id = var.cloudflare_account_id
  name       = "Open WebUI email PIN"
  type       = "onetimepin"
  config     = {}
}

resource "cloudflare_zero_trust_access_policy" "open_webui" {
  account_id       = var.cloudflare_account_id
  name             = "Open WebUI administrator only"
  decision         = "allow"
  session_duration = "8h"
  include = [for email in sort(tolist(var.open_webui_access_emails)) : {
    email = { email = email }
  }]
}

resource "cloudflare_zero_trust_access_application" "open_webui" {
  account_id                 = var.cloudflare_account_id
  name                       = "Open WebUI"
  domain                     = local.open_webui_hostname
  type                       = "self_hosted"
  session_duration           = "8h"
  allowed_idps               = [cloudflare_zero_trust_access_identity_provider.open_webui_pin.id]
  app_launcher_visible       = false
  http_only_cookie_attribute = true
  same_site_cookie_attribute = "lax"
  enable_binding_cookie      = true
  options_preflight_bypass   = false
  auto_redirect_to_identity  = true
  policies = [{
    id         = cloudflare_zero_trust_access_policy.open_webui.id
    precedence = 1
  }]
}

resource "kubernetes_secret_v1" "open_webui_dns01" {
  metadata {
    name      = "open-webui-dns01-token"
    namespace = data.kubernetes_namespace_v1.open_webui.metadata[0].name
  }

  type             = "Opaque"
  data_wo          = { "api-token" = var.cloudflare_dns01_api_token }
  data_wo_revision = 1 # New Secret; web/cloudflare-dns01-token separately rotates 1 -> 2.
}

resource "kubernetes_manifest" "open_webui_staging_issuer" {
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Issuer"
    metadata = {
      name      = "open-webui-letsencrypt-staging"
      namespace = data.kubernetes_namespace_v1.open_webui.metadata[0].name
    }
    spec = {
      acme = {
        server              = "https://acme-staging-v02.api.letsencrypt.org/directory"
        email               = var.acme_email
        privateKeySecretRef = { name = "open-webui-staging-account" }
        solvers = [{
          selector = { dnsNames = [local.open_webui_hostname] }
          dns01 = { cloudflare = { apiTokenSecretRef = {
            name = kubernetes_secret_v1.open_webui_dns01.metadata[0].name
            key  = "api-token"
          } } }
        }]
      }
    }
  }
  depends_on = [helm_release.cert_manager]
}

resource "kubernetes_manifest" "open_webui_staging_certificate" {
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Certificate"
    metadata = {
      name      = "open-webui-staging"
      namespace = data.kubernetes_namespace_v1.open_webui.metadata[0].name
    }
    spec = {
      dnsNames   = [local.open_webui_hostname]
      secretName = "open-webui-staging-tls"
      issuerRef = {
        name = kubernetes_manifest.open_webui_staging_issuer.manifest.metadata.name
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

resource "kubernetes_manifest" "open_webui_production_issuer" {
  count = local.open_webui_production ? 1 : 0
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Issuer"
    metadata = {
      name      = "open-webui-letsencrypt-production"
      namespace = data.kubernetes_namespace_v1.open_webui.metadata[0].name
    }
    spec = {
      acme = {
        server              = "https://acme-v02.api.letsencrypt.org/directory"
        email               = var.acme_email
        privateKeySecretRef = { name = "open-webui-production-account" }
        solvers = [{
          selector = { dnsNames = [local.open_webui_hostname] }
          dns01 = { cloudflare = { apiTokenSecretRef = {
            name = kubernetes_secret_v1.open_webui_dns01.metadata[0].name
            key  = "api-token"
          } } }
        }]
      }
    }
  }
  depends_on = [kubernetes_manifest.open_webui_staging_certificate]
}

resource "kubernetes_manifest" "open_webui_production_certificate" {
  count = local.open_webui_production ? 1 : 0
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Certificate"
    metadata = {
      name      = "open-webui-production"
      namespace = data.kubernetes_namespace_v1.open_webui.metadata[0].name
    }
    spec = {
      dnsNames   = [local.open_webui_hostname]
      secretName = "open-webui-production-tls"
      issuerRef = {
        name = kubernetes_manifest.open_webui_production_issuer[0].manifest.metadata.name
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

resource "kubernetes_ingress_v1" "open_webui_https" {
  count = local.open_webui_production ? 1 : 0
  metadata {
    name      = "open-webui-https"
    namespace = data.kubernetes_namespace_v1.open_webui.metadata[0].name
    annotations = {
      "traefik.ingress.kubernetes.io/router.entrypoints" = "websecure"
      "traefik.ingress.kubernetes.io/router.tls"         = "true"
    }
  }
  spec {
    ingress_class_name = helm_release.traefik.name
    tls {
      hosts       = [local.open_webui_hostname]
      secret_name = kubernetes_manifest.open_webui_production_certificate[0].manifest.spec.secretName
    }
    rule {
      host = local.open_webui_hostname
      http {
        path {
          path      = "/"
          path_type = "Prefix"
          backend {
            service {
              name = data.kubernetes_service_v1.open_webui.metadata[0].name
              port { number = 8080 }
            }
          }
        }
      }
    }
  }
}

resource "cloudflare_dns_record" "open_webui" {
  count   = var.open_webui_https_stage == "publish" ? 1 : 0
  zone_id = var.cloudflare_zone_id
  name    = local.open_webui_hostname
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.lab.id}.cfargotunnel.com"
  proxied = true
  ttl     = 1

  depends_on = [cloudflare_zero_trust_tunnel_cloudflared_config.lab, kubernetes_ingress_v1.open_webui_https]
}

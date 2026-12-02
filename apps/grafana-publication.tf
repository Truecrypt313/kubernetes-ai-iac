# Reuse the verified operator allowlist and email-PIN provider from Open WebUI.
# Access must exist before the tunnel route, and DNS is published last.
resource "cloudflare_zero_trust_access_policy" "grafana" {
  account_id       = var.cloudflare_account_id
  name             = "Grafana operators only"
  decision         = "allow"
  session_duration = "8h"
  include = [for email in sort(tolist(var.open_webui_access_emails)) : {
    email = { email = email }
  }]
}

resource "cloudflare_zero_trust_access_application" "grafana" {
  account_id                 = var.cloudflare_account_id
  name                       = "Grafana"
  domain                     = local.grafana_hostname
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
    id         = cloudflare_zero_trust_access_policy.grafana.id
    precedence = 1
  }]
}

resource "cloudflare_dns_record" "grafana" {
  zone_id = var.cloudflare_zone_id
  name    = local.grafana_hostname
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.lab.id}.cfargotunnel.com"
  proxied = true
  ttl     = 1

  depends_on = [cloudflare_zero_trust_tunnel_cloudflared_config.lab, kubernetes_ingress_v1.grafana_https]
}

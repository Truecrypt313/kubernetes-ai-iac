variable "metrics_server_kubelet_ca_pem" {
  description = "Public serving CA from the existing kind kubelet. Supply locally after validating its chain and node hostname; never supply a private key."
  type        = string
  sensitive   = true # Public material; keep the long PEM out of plan output.
  nullable    = false

  validation {
    condition = (
      can(regex("-----BEGIN CERTIFICATE-----", var.metrics_server_kubelet_ca_pem)) &&
      can(regex("-----END CERTIFICATE-----", var.metrics_server_kubelet_ca_pem)) &&
      !strcontains(var.metrics_server_kubelet_ca_pem, "PRIVATE KEY")
    )
    error_message = "Provide a public PEM certificate bundle, without private keys."
  }
}

resource "kubernetes_config_map_v1" "metrics_server_kubelet_ca" {
  metadata {
    name      = "metrics-server-kubelet-ca"
    namespace = "kube-system"
  }

  data = { "ca.crt" = var.metrics_server_kubelet_ca_pem }
}

resource "helm_release" "metrics_server" {
  name       = "metrics-server"
  namespace  = "kube-system"
  repository = "https://kubernetes-sigs.github.io/metrics-server/"
  chart      = "metrics-server"
  version    = "3.14.0"
  atomic     = true
  wait       = true
  timeout    = 300

  values = [yamlencode({
    fullnameOverride = "metrics-server"
    replicas         = 1
    image = {
      tag = "v0.9.0@sha256:d9862115e7c7881280d3d75ca26bda8ffc0fc213315979575bf23ce9826205c0"
    }
    service       = { type = "ClusterIP", port = 443 }
    containerPort = 10250
    hostNetwork   = { enabled = false }

    # kind's kubelet certificate has a DNS SAN, but no InternalIP SAN.
    # The existing node hostname resolves through the current cluster DNS.
    defaultArgs = [
      "--cert-dir=/tmp",
      "--kubelet-preferred-address-types=Hostname",
      "--kubelet-use-node-status-port",
      "--metric-resolution=15s",
    ]
    args = ["--kubelet-certificate-authority=/etc/kubelet-ca/ca.crt"]
    extraVolumes = [{
      name      = "kubelet-ca"
      configMap = { name = kubernetes_config_map_v1.metrics_server_kubelet_ca.metadata[0].name }
    }]
    extraVolumeMounts = [{
      name      = "kubelet-ca"
      mountPath = "/etc/kubelet-ca"
      readOnly  = true
    }]

    # Secure the second TLS connection too: kube-apiserver -> Metrics Server.
    # Reuse cert-manager; the chart creates its own Issuer and Certificate.
    apiService = { insecureSkipTLSVerify = false }
    tls = {
      type = "cert-manager"
      certManager = {
        addInjectorAnnotations = true
        duration               = "2160h"
        renewBefore            = "360h"
      }
    }

    resources = {
      requests = { cpu = "100m", memory = "200Mi" }
      limits   = { cpu = "500m", memory = "256Mi" }
    }
    # Keep upstream RBAC/security contexts and probes; no optional integrations.
    addonResizer   = { enabled = false }
    metrics        = { enabled = false }
    serviceMonitor = { enabled = false }
  })]

  depends_on = [helm_release.cert_manager]
}

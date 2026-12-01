variable "gpu_exporter_host_address" {
  description = "IPv4 gateway of the existing private kind bridge, discovered by host/gpu-monitoring/prepare.py and shared with its socket unit."
  type        = string
  nullable    = false

  validation {
    condition = (
      can(cidrnetmask("${var.gpu_exporter_host_address}/32")) &&
      can(regex("^(10\\.|172\\.(1[6-9]|2[0-9]|3[01])\\.|192\\.168\\.)", var.gpu_exporter_host_address))
    )
    error_message = "Provide a private RFC1918 IPv4 kind gateway, without a port or CIDR suffix."
  }
}

# Existing Prometheus already selects ScrapeConfigs with release=monitoring.
# This external host target needs no Service, Endpoints, Pod or GPU allocation.
resource "kubernetes_manifest" "gpu_host_scrape" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1alpha1"
    kind       = "ScrapeConfig"
    metadata = {
      name      = "nvidia-gpu-host"
      namespace = kubernetes_namespace_v1.monitoring.metadata[0].name
      labels    = { release = helm_release.monitoring.name }
    }
    spec = {
      jobName        = "nvidia-gpu-host"
      scheme         = "HTTP"
      metricsPath    = "/metrics"
      scrapeInterval = "30s"
      scrapeTimeout  = "10s"
      honorLabels    = false
      staticConfigs = [{
        targets = ["${var.gpu_exporter_host_address}:9835"]
        labels  = { gpu_source = "linux-mint-host" }
      }]
      # Only the required telemetry and collection-health series are ingested.
      # Unsupported values are not mapped to zero; runtime acceptance checks
      # must also require finite, physically plausible readings.
      metricRelabelings = [{
        action       = "keep"
        sourceLabels = ["__name__"]
        regex        = "nvidia_smi_(gpu_info|utilization_gpu_ratio|memory_(used|total)_bytes|temperature_gpu|power_draw_watts|clocks_current_(sm|memory)_clock_hz|last_collect_success|last_collect_success_timestamp_seconds|nvml_return_code)"
      }]
    }
  }
}

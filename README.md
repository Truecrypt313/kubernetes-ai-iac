# Kubernetes AI Platform Lab

**Self-hosted AI. GPU-accelerated inference. Infrastructure as code.**

A self-hosted AI platform built with Kubernetes, Terraform, Ollama and Open WebUI. Local models run on an NVIDIA RTX 3060, with multi-user chat protected by Cloudflare Access. This DevOps portfolio brings together reproducible infrastructure, persistent data, private monitoring and AI-assisted operations—with human approval before infrastructure changes.

[![AI-generated illustrative preview of Open WebUI in dark mode, not a live instance screenshot](docs/images/open-webui-preview.png)](docs/images/open-webui-preview.png)

*Illustrative preview: AI-generated artwork, not a screenshot of our live instance.*

![Kubernetes](https://img.shields.io/badge/Kubernetes-334155?style=flat-square&logo=kubernetes&logoColor=326CE5)
![Terraform](https://img.shields.io/badge/Terraform-334155?style=flat-square&logo=terraform&logoColor=B5A0FF)
![Docker](https://img.shields.io/badge/Docker-334155?style=flat-square&logo=docker&logoColor=2496ED)
![NVIDIA](https://img.shields.io/badge/NVIDIA-334155?style=flat-square&logo=nvidia&logoColor=76B900)
![Ollama](https://img.shields.io/badge/Ollama-334155?style=flat-square&logo=ollama&logoColor=white)
![Open WebUI](https://img.shields.io/badge/Open_WebUI-334155?style=flat-square)
![Cloudflare](https://img.shields.io/badge/Cloudflare-334155?style=flat-square&logo=cloudflare&logoColor=F38020)

[**Open WebUI ↗**](https://openweb.motion1.de) · [**Grafana ↗**](https://grafana.motion1.de) · [Website demo ↗](https://lab.motion1.de) · [Architecture](#architecture) · [Deployment guide — German](docs/deployment.md) · [Roadmap](#roadmap)

**Access:** Open WebUI and Grafana require the approved operator's email PIN and an existing application account. These services run on a local workstation; availability depends on the workstation and tunnel. The public website serves the default Nginx page.

## Platform at a glance

| Layer | Technologies | Implemented capabilities |
|---|---|---|
| Infrastructure | Kubernetes · Docker / kind · Terraform · Helm | Three Terraform roots for the cluster, platform apps and AI services; pinned providers and committed lockfiles. |
| Inference | NVIDIA · CDI · Ollama | Verified GPU inference, three persistent local models and automated model-pull jobs behind a private ClusterIP service. |
| Chat | Open WebUI | Multiple accounts, admin-managed model access, independent conversations and protected persistent storage. |
| HTTPS & access | Cloudflare · Traefik · cert-manager | Explicit Access allowlist, DNS and tunnel managed as code, automated Let's Encrypt certificates and validated origin TLS; no router port forwarding. |
| Observability | Prometheus · Grafana · Metrics Server | Prometheus Operator, Node Exporter and kube-state-metrics; Access-protected Grafana dashboards, Node/Pod CPU and RAM through the Metrics API and `kubectl top`, and private NVIDIA host telemetry through NVML. |
| Operations | Codex · Kubernetes MCP | Read-only inspection of approved `web` and `monitoring` resources from VS Code; reviewed plans before infrastructure changes. |

## Architecture

<a href="docs/images/architecture.png?raw=true">
  <img src="docs/images/architecture.png" alt="Kubernetes lab architecture" width="100%">
</a>

Cloudflare terminates browser TLS. Inside the cluster, cloudflared connects to `https://traefik.web.svc.cluster.local:443` and validates the origin certificate against **`lab.motion1.de`** (`no_tls_verify = false`). Traefik forwards HTTP to two Nginx replicas behind a ClusterIP service. Internal HTTP ingress remains available as a deliberate rollback option; TLS failures do not trigger an automatic downgrade.

cert-manager uses Cloudflare DNS-01 validation with separate staging and production issuers. Grafana uses its existing HTTPS ingress behind Cloudflare Access; Prometheus and the other monitoring services remain private. Kubernetes MCP runs locally over stdio, using a separate ServiceAccount and kubeconfig.

The `ai` namespace adds a private Ollama ClusterIP service and a protected model PVC. The RTX 3060 is allocated through containerd CDI and the official NVIDIA Device Plugin. All three existing models have passed GPU inference checks. A matched warm benchmark of `qwen2.5:1.5b` measured **24.25 tokens/s on CPU and 174.33 tokens/s on GPU (7.19×)**; the first GPU warm-up took about 69 seconds and is excluded from that comparison. [AI installation, measurements and limitations →](docs/deployment.md#ollama-und-optionale-nvidia-gpu-integration)

Open WebUI connects only to that internal Ollama backend. Its own ClusterIP service and 10 GiB PVC keep accounts and chat history separate from Ollama's model storage. At `https://openweb.motion1.de`, Cloudflare Access requires the approved operator's email PIN before the existing Open WebUI login. The connector validates the Access JWT and Traefik's certificate for this hostname. Public signup is disabled; AI NetworkPolicies restrict traffic, and Ollama remains private. [Publication checks and browser acceptance →](docs/deployment.md#veröffentlichung-und-externe-abnahme)

## AI-assisted infrastructure workflow

<a href="docs/images/ai-workflow.png?raw=true">
  <img src="docs/images/ai-workflow.png" alt="AI-assisted infrastructure workflow" width="100%">
</a>

Codex helps prepare changes and explain plans. The MCP server, [`containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server), provides read-only cluster context. Merge and apply are separate approval steps; the current workflow is manual. GitHub Actions validation is still on the roadmap.

## Security by design

| Control | Implementation |
|---|---|
| Least privilege | Dedicated MCP ServiceAccount; `get` and `list` only for selected resource types, scoped by RoleBindings to `web` and `monitoring`. No Secrets, pod exec, pod logs or writes. |
| Credential separation | MCP uses its own kubeconfig with a short-lived ServiceAccount token, never the administrator kubeconfig. Cloudflare DNS-01 uses a separate API token. |
| TLS validation | Public HTTPS, an encrypted Cloudflare tunnel and validated origin HTTPS using the Let's Encrypt production certificate. |
| AI access and isolation | One explicit Access email allowlist, no bypass, mandatory connector JWT validation, separate Open WebUI authentication and active AI NetworkPolicies. |
| Secret management | Cloudflare API credentials come from environment variables. Kubernetes Secret writes use write-only attributes; the DNS-01 token and Open WebUI bootstrap variables are ephemeral. Open WebUI uses a persistent, protected Secret; cert-manager manages certificate keys in Kubernetes. |
| Local secret protection | Kubeconfigs, state and saved plans are excluded from Git. Sensitive local files use mode `0600`; the tunnel token can still be present in Terraform state and plans. |
| Change control | Reviewed feature branches, inspected Terraform plans and explicit approval before merge or apply. Providers and charts are pinned; Nginx, Traefik, cloudflared and the kind node image also use digests. |

## Monitoring & observability

The `kube-prometheus-stack` Helm release provides cluster, node and workload dashboards. The screenshots below are from the actual lab. They show captured observations rather than benchmark results; some request/limit panels show **“No data”** where those resource settings are absent.

[![Grafana cluster dashboard showing CPU, memory and namespace resource usage](docs/images/grafana-cluster.png)](docs/images/grafana-cluster.png)

<details>
<summary><strong>Explore node and workload dashboards</strong></summary>

**Node view:** CPU, load, memory, disk and network metrics from Node Exporter.

[![Grafana Node Exporter dashboard showing local node resource metrics](docs/images/grafana-node.png)](docs/images/grafana-node.png)

**Workload view:** CPU and memory usage for the cert-manager pods.

[![Grafana namespace dashboard showing the three cert-manager workloads](docs/images/grafana-workloads.png)](docs/images/grafana-workloads.png)

</details>

Prometheus retains metrics for 24 hours on temporary storage, and Alertmanager is disabled. **Grafana runs with one ready replica on the protected 10 GiB PVC.** Recovery preserved all 25 dashboard models, 50 permission entries, the existing user and both data sources; the AI dashboard remains version 2. The chart's native dashboard initialization prevents the provisioning startup race, and Helm and Terraform are consistent. All previous backups are preserved.

Grafana is published at **[grafana.motion1.de](https://grafana.motion1.de)** through the existing tunnel and validated origin HTTPS. A separate Cloudflare Access application requires the same operator email-PIN allowlist as Open WebUI and mandatory connector JWT validation, followed by the existing Grafana login. **Personal external browser acceptance passed on 2 December 2026.** Prometheus remains private. [Recovery and publication checks →](docs/deployment.md#grafana-recovery-und-veröffentlichung)

### Kubernetes Metrics API

The official Metrics Server Helm chart **3.14.0** (Metrics Server **0.9.0**, image pinned by digest) is deployed and accepted as of **1 December 2026**. It provides private CPU and memory readings through `metrics.k8s.io/v1beta1` and `kubectl top`, alongside the existing Prometheus/Grafana stack. Both TLS connections are validated: Metrics Server trusts the existing kind kubelet CA and uses its resolvable node hostname; the API server trusts a serving certificate maintained by the existing cert-manager.

The approved apply added exactly two Terraform resources, with no updates or deletions. The Pod is ready, the certificate is `Ready=True`, and the APIService is `Available=True`; all three full Terraform plans subsequently showed no changes. Seven initial CA-injector errors about the not-yet-available certificate/Secret were accepted as a provisionally explained initialization effect; no related errors recurred after certificate readiness through the 09:57 CET recheck. At 09:10:05 CET, the node reported **239m CPU / 3565Mi RAM** and Metrics Server **3m / 19Mi**. [Timeline, application measurements and acceptance commands →](docs/deployment.md#kubernetes-metrics-server)

The local kubelet CA input must be refreshed after a node rebuild or CA replacement. Metrics Server provides recent resource usage, not historical monitoring or GPU metrics.

### Private host GPU telemetry

GPU monitoring is deployed and accepted as of **1 December 2026**, using the verified upstream release of **nvidia_gpu_exporter v2.0.0** (`utkuozdemir/nvidia_gpu_exporter`) and its native NVML backend. The archive and binary are pinned by SHA-256. A dedicated system user, a restricted systemd service and a socket bound to the private kind bridge avoid privileged Pods and any additional Kubernetes GPU allocation. Prometheus discovers the host through one declarative `ScrapeConfig`.

The approved apply added exactly one ScrapeConfig, with no updates or deletions. Prometheus loaded it automatically without restarting; the GPU target passed three consecutive scrapes with fresh, successful NVML collections. All 12 existing targets remained UP. The final observed sample reported **29% GPU utilization, 826.56 MiB of 12,288 MiB VRAM, 46°C, 22.942 W and 735/810 MHz SM/memory clocks**. Values describe the whole host GPU and are time-separated from `nvidia-smi`, not an Ollama performance benchmark. Unsupported metrics are omitted. Host sandbox and network boundary checks passed; final full plans for all three roots showed no planned changes. [Host security, measured comparisons and acceptance commands →](docs/deployment.md#gpu-monitoring-privater-host-exporter)

### AI Infrastructure dashboard

The versioned [AI Infrastructure dashboard](dashboards/ai-infrastructure.json) brings host GPU history, node CPU/RAM, Ollama and Open WebUI resource usage, requests/limits, pod health and collection status into one view. It uses the existing Prometheus datasource and Grafana dashboard sidecar, with a stable UID and a default one-hour time range. Host GPU readings are explicitly separated from application metrics; missing data stays missing, and unhealthy or stale GPU readings appear as gaps.

**Version 2 is deployed and technically verified as of 1 December 2026.** The existing sidecar loaded the approved presentation update automatically. All 30 panels render with short labels, readable stat values and explicit timeline states; 28 instant and 19 historical queries passed through Grafana. The 24 original dashboards are preserved, with **25 dashboards and 13/13 targets UP** in total. Final full plans for all three roots showed no changes. **The operator completed personal visual acceptance successfully on 1 December 2026.** [Provisioning, technical acceptance and local access →](docs/deployment.md#grafana-ai-infrastructure-dashboard)

<details>
<summary><strong>View delivery evidence: Cloudflare, website and Kubernetes MCP</strong></summary>

**Cloudflare:** domain overview showing proxied traffic for `motion1.de`.

[![Cloudflare overview for motion1.de showing the domain is proxied](docs/images/cloudflare.png)](docs/images/cloudflare.png)

**Website:** the Nginx page served by the demo.

[![Default Nginx welcome page served by the lab](docs/images/website.png)](docs/images/website.png)

**Kubernetes MCP:** a read-only workload health report for `web` and `monitoring`, including the assessment limits imposed by RBAC.

[![Kubernetes MCP health report showing ready workloads and read-only assessment limits](docs/images/kubernetes-mcp.png)](docs/images/kubernetes-mcp.png)

</details>

## Validation & operating limits

| Recorded check | Result |
|---|---|
| HTTPS & monitoring · 27 November 2026 | Public and local HTTPS returned HTTP/2 200 with valid certificates; both Nginx replicas were ready; Prometheus reported 12/12 scrape targets up. [Validation records →](docs/deployment.md#cloudflare-tunnel) |
| Persistence & user access · 29 November 2026 | The administrator changed the initial password and verified two regular accounts with independent logins and conversations after granting model access. Replacing only the Open WebUI pod preserved all accounts, four chats, 20 messages and three model access grants. AI and cluster plans showed no drift. [Acceptance evidence →](docs/deployment.md#abnahme-und-persistenznachweis-am-29112026) |
| External access · 30 November 2026 | The operator confirmed Access, email PIN, the existing Open WebUI login, preserved chat history, model access and AI responses over public HTTPS. Prior negative tests redirected unauthenticated and forged requests to Access. Final full plans for all three Terraform roots showed zero infrastructure changes; formatting and validation passed. [Publication evidence →](docs/deployment.md#veröffentlichung-und-externe-abnahme) |

The staged publication added one DNS record and updated the existing tunnel, with no deletions. Accounts, conversations, model permissions, PVCs and GPU allocation were preserved. Ollama, monitoring and the Kubernetes API remain private.

SmolLM2 rejects tool-calling requests. Optional RAG embeddings are unavailable in offline mode without a cached model. These are documented limitations; the chat acceptance covers the existing Ollama models. Recorded checks describe observed results rather than uptime or performance guarantees.

## Repository structure

```text
.
├── README.md                    # Portfolio overview
├── cluster/
│   ├── main.tf                  # Single-node kind cluster
│   └── .terraform.lock.hcl       # Cluster provider versions and checksums
├── apps/
│   ├── main.tf                  # Workloads, tunnel, TLS, monitoring and MCP RBAC
│   ├── metrics-server.tf        # Private Metrics API with validated TLS
│   ├── gpu-monitoring.tf        # Private host GPU telemetry scrape target
│   ├── grafana-ai-dashboard.tf  # AI dashboard provisioned by the existing sidecar
│   └── .terraform.lock.hcl       # Application provider versions and checksums
├── dashboards/                 # Versioned AI dashboard JSON and PromQL smoke checks
├── ai/
│   ├── main.tf                  # Ollama, persistent models and optional GPU plugin
│   ├── open-webui.tf            # Chat UI, protected data PVC and admin bootstrap
│   ├── prepare-kind-gpu.py      # Preview or explicitly prepare the existing kind node
│   └── .terraform.lock.hcl       # AI provider versions and checksums
├── labs/ollama/                 # Original CPU manifests and a separate CUDA test pod
├── host/gpu-monitoring/          # Pinned exporter preparation and systemd configuration
├── .codex/
│   ├── config.toml              # Project-local Codex MCP integration
│   └── kubernetes-mcp.toml      # Read-only tools and Secret access restrictions
├── .gitignore                   # Keeps local credentials, state and plans out of Git
└── docs/
    ├── deployment.md            # Full technical guide and validation history (German)
    └── images/                  # Diagrams, illustrative preview and six lab screenshots
```

For exact versions, required environment variables, installation ordering, port-forward commands, TLS checks and MCP setup, see the **[deployment guide](docs/deployment.md)**. It preserves the previous technical README, including its project rules and verification history. Run its commands from the repository root.

## Roadmap

- [x] Remove the old infrastructure and initialize Git.
- [x] Provision the local Kubernetes cluster with Terraform.
- [x] Deploy two Nginx replicas, a ClusterIP service and Traefik ingress.
- [x] Delegate the domain to Cloudflare and manage tunnel + DNS through Terraform.
- [x] Issue Let's Encrypt staging and production certificates with DNS-01.
- [x] Enable Traefik HTTPS and fully validated Cloudflare origin TLS.
- [x] Deploy private Prometheus and Grafana monitoring.
- [x] Integrate a local Kubernetes MCP server with read-only RBAC.
- [x] Provision private Ollama inference and three persistent models with Terraform.
- [x] Validate NVIDIA CDI, GPU allocation and Ollama GPU inference.
- [x] Deploy private Open WebUI, verify multiple users and model permissions, and confirm persistence after pod replacement.
- [x] Publish Open WebUI through Cloudflare Access and validated HTTPS, enforce AI NetworkPolicies, and complete personal external browser acceptance.
- [x] Deploy and accept the Kubernetes Metrics API and `kubectl top` with validated TLS.
- [x] Deploy and accept private host GPU telemetry with a restricted systemd service and declarative Prometheus ScrapeConfig.
- [x] Deploy the versioned AI Infrastructure Grafana dashboard and verify provisioning, live queries and version 2 presentation.
- [x] Complete personal browser acceptance of the deployed AI Infrastructure dashboard.
- [x] Complete Grafana publication phase 1: verify a consistent backup and an isolated restore, preserve accounts and permissions, and remove temporary test containers. [Acceptance results →](docs/deployment.md#abschluss-phase-1-vollständig-bestanden)
- [x] Complete Grafana publication phase 2: provision the protected 10 GiB PVC and verify `Pending` is caused by `WaitForFirstConsumer`. [Storage acceptance →](docs/deployment.md#grafana-veröffentlichung-phase-2-persistenter-speicher)
- [x] Complete Grafana publication phase 3, step 1: deploy and verify staging TLS, DNS-01 validation and challenge cleanup. [TLS acceptance →](docs/deployment.md#grafana-veröffentlichung-phase-3-tls-und-privater-ingress)
- [x] Complete Grafana publication phase 3, step 2: deploy production TLS and verify DNS-01 cleanup, hostname, validity and the chain against system CAs. [Production acceptance →](docs/deployment.md#schritt-2-production-zertifikat-bereitgestellt-und-geprüft)
- [x] Complete Grafana publication phase 3, step 3: deploy and accept private HTTPS ingress, validated TLS and public Host-header isolation; **phase 3 complete**. [Private HTTPS acceptance →](docs/deployment.md#freigegebenes-privates-ingress-apply-und-phase-3-abnahme)
- [x] Complete Grafana publication phase 4: recover the original data on the PVC, enable native dashboard initialization and verify login, all dashboards, permissions and 13/13 targets. [Recovery →](docs/deployment.md#grafana-recovery-und-veröffentlichung)
- [x] Publish existing Grafana at `grafana.motion1.de` behind a separate Cloudflare Access application, the shared operator allowlist, mandatory JWT validation and fully validated HTTPS; personal external browser acceptance passed on 2 December 2026.
- [ ] Build a Kubernetes operator in Go for model management after GPU integration.
- [ ] Add GitHub Actions for code validation.
- [ ] Verify a complete infrastructure teardown and rebuild.

# Kubernetes Platform Lab

**Infrastructure as code. Validated HTTPS. Observable workloads. AI-assisted operations.**

A DevOps portfolio project that provisions a public HTTPS service and an Access-protected, self-hosted AI chat platform on a local Kubernetes cluster using Terraform and Helm. It demonstrates infrastructure delivery, operational verification and a read-only AI integration—with human approval before infrastructure changes.

![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=flat-square&logo=kubernetes&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?style=flat-square&logo=terraform&logoColor=white)
![Helm](https://img.shields.io/badge/Helm-0F1689?style=flat-square&logo=helm&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Traefik](https://img.shields.io/badge/Traefik-24A1C1?style=flat-square&logo=traefikproxy&logoColor=white)
![Cloudflare](https://img.shields.io/badge/Cloudflare-F38020?style=flat-square&logo=cloudflare&logoColor=white)
![cert-manager](https://img.shields.io/badge/cert--manager-0066FF?style=flat-square)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?style=flat-square&logo=prometheus&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-F46800?style=flat-square&logo=grafana&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-read--only-334155?style=flat-square)

[**Live demo ↗**](https://lab.motion1.de) · [Architecture](#architecture) · [Deployment guide — German](docs/deployment.md) · [Roadmap](#roadmap)

> **Locally hosted:** the demo runs on a local workstation through Cloudflare Tunnel. Availability depends on the workstation and connector. It serves the default Nginx page; the infrastructure is the portfolio deliverable.

## What this project demonstrates

| Area | Implemented capability |
|---|---|
| Infrastructure as code | Three Terraform configurations: the kind cluster, platform applications and private AI services, with pinned providers and committed lockfiles. |
| Application delivery | Two Nginx replicas behind a ClusterIP service and Traefik HTTP/HTTPS ingress. |
| Public access | Terraform-managed Cloudflare Tunnel and DNS, with no router port forwarding. |
| Certificate lifecycle | cert-manager with separate Let's Encrypt staging and production issuers, DNS-01 validation and a production TLS certificate. |
| Observability | Prometheus Operator, Prometheus, Grafana, Node Exporter and kube-state-metrics, accessed privately through local port forwarding. |
| AI-assisted operations | Codex in VS Code uses a local Kubernetes MCP server to inspect approved resources in `web` and `monitoring`. |
| Local AI inference | Private Ollama service with persistent models, automated pull jobs and verified NVIDIA GPU inference through CDI. |
| Multi-user AI chat | Open WebUI with authentication, admin-managed accounts and model access, separate chat contexts, and protected persistent storage; HTTPS through Cloudflare Access with an explicit operator allowlist. |

**Recorded verification — 27 November 2026:** public and local HTTPS returned HTTP/2 200 with valid certificates; both Nginx replicas were ready; Prometheus reported 12/12 scrape targets up. These are documented test results, not uptime or performance guarantees. [Validation records and commands →](docs/deployment.md#cloudflare-tunnel)

## Architecture

<a href="docs/images/architecture.png?raw=true">
  <img src="docs/images/architecture.png" alt="Kubernetes lab architecture" width="100%">
</a>

Cloudflare terminates browser TLS. Inside the cluster, cloudflared connects to `https://traefik.web.svc.cluster.local:443` and validates the origin certificate against **`lab.motion1.de`** (`no_tls_verify = false`). Traefik forwards HTTP to Nginx. Internal HTTP ingress remains available as a deliberate rollback option; TLS failures do not trigger an automatic downgrade.

cert-manager uses Cloudflare DNS-01 validation with separate staging and production issuers. The monitoring stack has no public Ingress. Kubernetes MCP runs locally over stdio, using a separate ServiceAccount and kubeconfig.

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

Prometheus retains metrics for 24 hours. Prometheus and Grafana use temporary storage, and Alertmanager is disabled. This is a single-node learning environment; persistent monitoring storage and high availability are outside the current implementation. [Local access and operational notes →](docs/deployment.md#lokales-monitoring)

<details>
<summary><strong>View delivery evidence: Cloudflare, website and Kubernetes MCP</strong></summary>

**Cloudflare:** domain overview showing proxied traffic for `motion1.de`.

[![Cloudflare overview for motion1.de showing the domain is proxied](docs/images/cloudflare.png)](docs/images/cloudflare.png)

**Website:** the Nginx page served by the demo.

[![Default Nginx welcome page served by the lab](docs/images/website.png)](docs/images/website.png)

**Kubernetes MCP:** a read-only workload health report for `web` and `monitoring`, including the assessment limits imposed by RBAC.

[![Kubernetes MCP health report showing ready workloads and read-only assessment limits](docs/images/kubernetes-mcp.png)](docs/images/kubernetes-mcp.png)

</details>

## Repository structure

```text
.
├── README.md                    # Portfolio overview
├── cluster/
│   ├── main.tf                  # Single-node kind cluster
│   └── .terraform.lock.hcl       # Cluster provider versions and checksums
├── apps/
│   ├── main.tf                  # Workloads, tunnel, TLS, monitoring and MCP RBAC
│   └── .terraform.lock.hcl       # Application provider versions and checksums
├── ai/
│   ├── main.tf                  # Ollama, persistent models and optional GPU plugin
│   ├── open-webui.tf             # Private chat UI, protected data PVC and admin bootstrap
│   ├── prepare-kind-gpu.py      # Preview or explicitly prepare the existing kind node
│   └── .terraform.lock.hcl       # AI provider versions and checksums
├── labs/ollama/                 # Original CPU manifests and a separate CUDA test pod
├── .codex/
│   ├── config.toml              # Project-local Codex MCP integration
│   └── kubernetes-mcp.toml      # Read-only tools and Secret access restrictions
├── .gitignore                   # Keeps local credentials, state and plans out of Git
└── docs/
    ├── deployment.md            # Full technical guide and validation history (German)
    └── images/                  # Six reviewed screenshots from the running lab
```

For exact versions, required environment variables, installation ordering, port-forward commands, TLS checks and MCP setup, see the **[deployment guide](docs/deployment.md)**. It preserves the previous technical README, including its project rules and verification history. Run its commands from the repository root.

**Open WebUI acceptance — 29 November 2026:** the administrator changed the initial password and verified two regular accounts with independent logins and conversations after granting model access. A controlled replacement of only the Open WebUI pod preserved all accounts, four chats, 20 messages and three model access grants; the AI and cluster plans showed no drift. SmolLM2 rejects tool-calling requests, and optional RAG embeddings are unavailable in offline mode without a cached model. [Acceptance evidence, access and limitations →](docs/deployment.md#abnahme-und-persistenznachweis-am-29112026)

**External Open WebUI acceptance — 30 November 2026:** the operator confirmed Cloudflare Access, email PIN, the existing Open WebUI login, preserved chat history, model access and AI responses over the public HTTPS path. Production TLS, mandatory connector JWT validation, AI NetworkPolicies and the HTTPS profile are deployed. The publication added exactly one DNS record and updated the existing tunnel, with no deletions; prior negative tests redirected unauthenticated and forged requests to Access. Final full plans for `cluster/`, `apps/` and `ai/` show zero infrastructure changes; formatting and validation passed. Ollama, monitoring and the Kubernetes API remain private. [Publication evidence and access →](docs/deployment.md#veröffentlichung-und-externe-abnahme)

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
- [ ] Build a Kubernetes operator in Go for model management after GPU integration.
- [ ] Add GitHub Actions for code validation.
- [ ] Verify a complete infrastructure teardown and rebuild.

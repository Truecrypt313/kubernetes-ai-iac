# Kubernetes AI Infrastructure as Code

## Projektziel

Automatisierte Bereitstellung einer lokalen Kubernetes-Infrastruktur mit Terraform, öffentlich erreichbarer Webseite, DNS, HTTPS, privatem Monitoring und einer selbst gehosteten KI-Chatplattform für mehrere Benutzer mit Cloudflare-Access-geschütztem HTTPS-Zugang.

Das Projekt dient als DevOps-Portfolio und demonstriert KI-gestützte Infrastructure as Code.

## Technologie-Stack

| Technologie | Aufgabe |
|---|---|
| Terraform | Infrastruktur als Code |
| Docker / kind | Lokaler Kubernetes-Cluster |
| Helm | Installation von Kubernetes-Anwendungen |
| Nginx | Webserver |
| Traefik | Ingress und Load Balancing |
| Cloudflare Tunnel | Öffentliche Erreichbarkeit |
| Cloudflare DNS | DNS-Verwaltung |
| cert-manager / Let's Encrypt | Automatische TLS-Zertifikate |
| Prometheus Operator / Grafana | Monitoring |
| Kubernetes Metrics Server | Private CPU-/RAM-Metrics-API für `kubectl top`, bereitgestellt und abgenommen |
| NVIDIA GPU Exporter / systemd | Private Host-GPU-Telemetrie über NVML und Prometheus-ScrapeConfig; bereitgestellt und abgenommen |
| Git / GitHub | Versionierung und CI |
| Codex / MCP | KI-gestützte Infrastrukturverwaltung |
| Ollama / NVIDIA CDI | Lokale GPU-beschleunigte Modellinferenz |
| Open WebUI / Cloudflare Access | Chatplattform mit Benutzerkonten, Modellfreigaben, persistenten Chats und explizit freigegebenem HTTPS-Zugang |

## Roadmap

- [x] Alte Infrastruktur vollständig entfernen
- [x] Git-Projekt initialisieren
- [x] Kubernetes-Cluster mit Terraform bereitstellen
- [x] Nginx-Webseite mit Deployment und Service bereitstellen
- [x] Traefik installieren
- [x] Cloudflare mit motion1.de verbinden
- [x] Tunnel und DNS über Terraform konfigurieren
- [x] Automatische Zertifikatsverwaltung und Traefik-HTTPS einrichten
- [x] Cloudflare-Tunnel auf validiertes Origin-HTTPS umstellen
- [x] Prometheus und Grafana bereitstellen
- [x] Kubernetes MCP in Codex integrieren
- [x] Ollama mit persistenten Modellen und NVIDIA-GPU-Inferenz bereitstellen
- [x] Open WebUI mit mehreren Benutzern und Modellfreigaben bereitstellen und Datenerhalt nach Pod-Neustart prüfen
- [x] Open WebUI über Cloudflare Access und validiertes HTTPS veröffentlichen, AI-NetworkPolicies aktivieren und externe Browser-Abnahme abschließen
- [x] Kubernetes Metrics API und `kubectl top` mit vollständiger TLS-Validierung bereitstellen und abnehmen
- [x] Private Host-GPU-Telemetrie mit eingeschränktem systemd-Dienst und deklarativer Prometheus-ScrapeConfig bereitstellen und abnehmen
- [x] Eigenes Grafana AI Infrastructure Dashboard bereitstellen und Provisionierung, Live-Abfragen und Darstellung von Version 2 technisch prüfen
- [x] Persönliche Browser-Abnahme des bereitgestellten AI Infrastructure Dashboards abschließen
- [ ] Kubernetes-Operator in Go zur Modellverwaltung entwickeln
- [ ] GitHub Actions für Codevalidierung einrichten
- [ ] Vollständigen Aufbau und Abbau testen

## Aktuelle Architektur

```text
Browser ── HTTPS ──► Cloudflare ── verschlüsselter Tunnel ──► cloudflared in kind
                                                            └─ HTTPS:443 ─► Traefik ── HTTP:80 ─► Nginx (2 Pods)
```

Cloudflare liefert `https://lab.motion1.de` aus. `cloudflared` baut den Tunnel
aus dem Cluster heraus auf und verbindet sich per HTTPS mit Traefik. Dabei
prüft es Zertifikatskette, Gültigkeit und Hostname `lab.motion1.de` vollständig.
cert-manager stellt das Let's-Encrypt-Produktionszertifikat per Cloudflare-DNS-01
bereit. Traefik leitet intern per HTTP an die beiden Nginx-Pods weiter.
Prometheus und Grafana sind lokal per Port-Forwarding erreichbar.
Codex liest freigegebene Kubernetes-Ressourcen über einen lokalen MCP-Prozess.
`cluster/` verwaltet kind, `apps/` die Web-Plattform und den Cloudflare-Tunnel,
`ai/` Ollama, das GPU-Plugin und Open WebUI. Die KI-Chatplattform läuft lokal
und ist über `https://openweb.motion1.de` erreichbar:
Browser → Cloudflare Access mit E-Mail-PIN → bestehender Tunnel → cloudflared
mit verpflichtender Access-JWT-Prüfung → Traefik mit vollständig validiertem
Origin-TLS → Open-WebUI-Anmeldung → interner Ollama-Service.
AI-NetworkPolicies begrenzen die erlaubten Verbindungen. Ollama, Monitoring
und Kubernetes-API erhalten keine öffentliche Route.
Traefiks interner HTTP-Entrypoint bleibt als manueller Rückfallweg erhalten.

## KI-Workflow

Natürliche Sprache → Terraform-Code → Git Pull Request → Validierung → Terraform Plan → Manuelle Freigabe → Terraform Apply

Codex verwendet einen lokalen Kubernetes-MCP-Server für lesende Cluster-Abfragen.

## Projektregeln

- Möglichst wenig Code, Dateien und Abhängigkeiten.
- Keine unnötigen Abstraktionen oder eigenen Frameworks.
- Ausschließlich etablierte Werkzeuge und Provider.
- Keine kostenpflichtige Cloud-Infrastruktur.
- Feste Provider-, Chart- und Image-Versionen.
- Keine Zugangsdaten, kubeconfigs oder Terraform-State-Dateien in Git.
- Keine öffentlichen Kubernetes-, MCP- oder Monitoring-Schnittstellen.
- Keine Infrastrukturänderungen ohne Freigabe.
- Kleine, nachvollziehbare Git-Commits und Pull Requests.
- Alle Komponenten müssen reproduzierbar bereitgestellt und entfernt werden können.
- Technische Entscheidungen und wichtige Befehle kurz dokumentieren.

## Erfolgskriterien

- Kubernetes-Cluster vollständig aus Terraform-Code erzeugbar.
- Webseite öffentlich über HTTPS erreichbar.
- Monitoring funktionsfähig.
- Infrastruktur durch Code skalierbar.
- KI kann Infrastrukturänderungen vorbereiten und den Cluster analysieren.
- Vollständiger Neuaufbau und Abbau reproduzierbar.

## Umgebung

- Linux Mint
- Terraform 1.17.2
- Docker 29.1.3
- kind 0.33.0
- kubectl 1.37.3
- Helm 4.3.2
- Domain: motion1.de (STRATO)

## Lokaler Kubernetes-Cluster

`cluster/main.tf` beschreibt einen einzelnen kind-Knoten mit dem Namen
`kubernetes-ai-iac`. Der Knoten betreibt die Kubernetes-Steuerung und kann
auch die späteren Anwendungen ausführen. Die Kubernetes-API ist vom Host
aus nur über `127.0.0.1` und einen automatisch gewählten Port erreichbar.

Die Konfiguration verwendet Terraform 1.17.2, den Community-Provider
[`tehcyx/kind` 0.13.0](https://github.com/tehcyx/terraform-provider-kind/tree/v0.13.0)
mit eingebettetem kind 0.33.0 und das
[`kindest/node`-Image für Kubernetes 1.35.8](https://github.com/kubernetes-sigs/kind/releases/tag/v0.33.0).
Der Image-Digest fixiert den genauen Inhalt. Die versionierte Datei
`cluster/.terraform.lock.hcl` fixiert die Provider-Auswahl und Prüfsummen.
Änderungen an der Cluster-Konfiguration erfordern beim kind-Provider einen
Neuaufbau und müssen deshalb vor der Ausführung geprüft werden.

Kubernetes 1.35 ist als gemeinsame Basis für den späteren Helm-Provider 3.3.0
(eingebettetes Helm 3.20.2) und cert-manager 1.21.3 vorgesehen.
Quellen: [Helm-Provider](https://github.com/hashicorp/terraform-provider-helm/releases/tag/v3.3.0),
[Helm-Kompatibilität](https://helm.sh/docs/v3/topics/version_skew/),
[cert-manager-Kompatibilität](https://cert-manager.io/docs/releases/).
Für die Cluster-Prüfung wurde kubectl 1.35.8 aus dem separaten Projektcache
verwendet. Das systemweit installierte kubectl 1.37.3 liegt außerhalb der
[unterstützten Versionsabweichung](https://kubernetes.io/releases/version-skew-policy/).

Vom Projektverzeichnis aus prüfen:

```sh
terraform -chdir=cluster init -input=false
terraform -chdir=cluster fmt -check
terraform -chdir=cluster validate
terraform -chdir=cluster plan -input=false -detailed-exitcode
```

Am 27.11.2026 waren Initialisierung, Formatierung und Validierung erfolgreich.
Der gespeicherte Plan enthielt ausschließlich die Erstellung von `kind_cluster.lab`
(Exitcode 2). `terraform apply` mit diesem Plan erstellte genau eine Ressource.
Der Folgeplan meldete keine Änderungen (Exitcode 0).

Die Kubernetes-API meldete unter `/readyz` den Status `ok`. Client und Server
meldeten Version 1.35.8. Der einzige Knoten war `Ready`, alle fünf Namespaces
waren `Active`. Die acht Pods in `kube-system` und der Pod in
`local-path-storage` liefen und waren bereit. Der vollständige Abbau und
Neuaufbau bleibt ein eigener Roadmap-Schritt.

`cluster/kubeconfig` und `cluster/terraform.tfstate` haben Modus `0600`
(nur der Besitzer darf lesen und schreiben). Git ignoriert beide Dateien,
die lokalen Terraform-Daten, gespeicherte Pläne und lokale Geheimnisse.
Der State kann private Cluster-Schlüssel enthalten und muss außerhalb von
Git geschützt aufbewahrt und gesichert werden.

## Nginx und Traefik

`apps/main.tf` verwendet die bestehende Cluster-kubeconfig und einen eigenen
Terraform-State. Der Namespace `web` enthält zwei Nginx-Pods, ihren internen
Service und Traefik. Der Ingress leitet `lab.motion1.de` über Traefik an den
Nginx-Service weiter. Beide Services sind vom Typ `ClusterIP`.

Die App-Konfiguration fixiert die Provider Kubernetes 3.5.0 und Helm 3.3.0,
Nginx 1.30.8 sowie das [offizielle Traefik-Chart 43.0.0](https://github.com/traefik/traefik-helm-chart/releases/tag/v43.0.0)
mit Traefik 3.8.0. Beide Images sind per Digest festgelegt. Das Chart verlangt
Kubernetes ab 1.30. Der vorhandene Cluster mit 1.35.8 liegt außerdem im
unterstützten Bereich des im Helm-Provider eingebetteten Helm 3.20.2.

Vom Projektverzeichnis aus prüfen:

```sh
terraform -chdir=apps init -input=false -lockfile=readonly
terraform -chdir=apps fmt -check
terraform -chdir=apps validate
```

Für den App-Plan sind die unten dokumentierten Cloudflare-Variablen nötig.

Am 27.11.2026 erstellte `terraform apply` mit dem geprüften Plan genau fünf
Ressourcen. Beide Nginx-Pods waren bereit und im Service registriert. Traefik
lief mit einer bereiten Replika. Beide Services waren `ClusterIP` auf Port 80.
Der Ingress leitete `lab.motion1.de` an Nginx. Der lokale HTTP-Test lieferte
Status `200` mit der Nginx-Startseite und `404` für einen anderen Host.
Die Folgepläne für `apps/` und `cluster/` meldeten keine Änderungen.

Für den lokalen Aufruf im ersten Terminal auf die beiden Deployments warten
und Traefik an Port 8080 weiterleiten:

```sh
kubectl_lab="${XDG_CACHE_HOME:-$HOME/.cache}/kubernetes-ai-iac/kubectl/v1.35.8/kubectl"
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n web rollout status deployment/nginx --timeout=120s
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n web rollout status deployment/traefik --timeout=120s
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n web port-forward --address=127.0.0.1 svc/traefik 8080:80
```

Im zweiten Terminal die Nginx-Startseite über den Ingress abrufen:

```sh
curl -fsS -H 'Host: lab.motion1.de' http://127.0.0.1:8080/ | grep -F 'Welcome to nginx!'
```

Der `Host`-Header wählt die Ingress-Regel aus. Der Aufruf verwendet die lokale
IP und funktioniert unabhängig vom öffentlichen DNS. Port-Forwarding mit
`Ctrl+C` beenden.

## Cloudflare DNS

`motion1.de` ist seit dem 27.11.2026 öffentlich an `major.ns.cloudflare.com`
und `maleah.ns.cloudflare.com` delegiert. Beide Nameserver antworten
autoritativ. Cloudflare liefert die Seite unter `https://lab.motion1.de` aus.

## Cloudflare Tunnel

`apps/main.tf` beschreibt einen von Cloudflare verwalteten Tunnel mit dem
[Cloudflare-Provider 5.29.0](https://github.com/cloudflare/terraform-provider-cloudflare/releases/tag/v5.29.0).
Seine einzige öffentliche Route ist `lab.motion1.de`. Sie führt über `cloudflared`
zu `https://traefik.web.svc.cluster.local:443` und über den HTTPS-Ingress
zu Nginx. Andere Hostnamen erhalten HTTP 404. Terraform legt den proxied CNAME
erst an, wenn der Connector bereit ist.

Im Namespace `web` läuft dafür eine Replika von `cloudflared` 2026.11.2 mit
festem Image-Digest. Sie liest den Tunnel-Token aus einem schreibgeschützt
eingebundenen Kubernetes-Secret und baut ausgehende Verbindungen zu Cloudflare
auf. Der Connector benötigt ausgehenden Zugriff auf Port 7844 (UDP für QUIC
oder TCP für HTTP/2). Der interne Weg zu Traefik nutzt HTTPS mit
`originServerName = lab.motion1.de` und `noTLSVerify = false`.

Für den authentifizierten Plan im vorbereiteten Terminal werden diese
Umgebungsvariablen benötigt:

| Variable | Zweck |
|---|---|
| `CLOUDFLARE_API_TOKEN` | API-Token mit `Cloudflare Tunnel Write` im Zielkonto und `DNS Write` für `motion1.de` |
| `TF_VAR_cloudflare_account_id` | Account-ID des Zielkontos |
| `TF_VAR_cloudflare_zone_id` | Zone-ID von `motion1.de` im selben Konto |

Die Werte lokal in der Umgebung setzen, etwa über einen Passwortmanager.
Bei einem Neuaufbau im Cloudflare-Dashboard prüfen, dass die Zone `Active`
ist und `lab.motion1.de` nicht durch einen anderen DNS-Eintrag belegt ist.
Vom Projektverzeichnis aus:

```sh
set +x
umask 077
if test -f apps/terraform.tfstate; then chmod 600 apps/terraform.tfstate; fi
plan_dir=$(mktemp -d "${TMPDIR:-/tmp}/kubernetes-ai-iac-plan.XXXXXXXX")
TF_LOG=OFF terraform -chdir=apps plan -input=false -out="$plan_dir/cloudflare.tfplan"
```

Der API-Token wird direkt aus der Umgebung des Providers gelesen. Der separate
Tunnel-Token kann über die Cloudflare-Datenquelle im State und in späteren
Plänen stehen. Das Secret nutzt `data_wo`, damit die Kubernetes-Ressource den
Token dort nicht zusätzlich ablegt. State, Backups und Pläne sind lokale
Geheimnisdateien und gehören nicht in Git oder in geteilte Ausgaben. State und
Plan im Modus `0600` halten, Pläne nach Gebrauch löschen und für die Prüfung
die normale Terraform-Ausgabe ohne Debug-Logs oder JSON-Export verwenden.

Der authentifizierte Plan und das manuelle Apply vom 27.11.2026 meldeten je
fünf neue Ressourcen, keine Änderungen und keine Löschungen. Bei der
Laufzeitprüfung war `cloudflared` bereit und hatte vier Tunnel-Verbindungen
registriert. Die öffentliche Seite lieferte HTTP/2 200 über Cloudflare mit
gültigem TLS und der Nginx-Startseite „Welcome to nginx!“.

Nach dem manuellen Apply von PR #10 (`0 added, 1 changed, 0 destroyed`)
bestätigten die Connector-Logs am 27.11.2026 um 18:50 MEZ die Übernahme der
HTTPS-Route mit genau diesen TLS-Einstellungen. Seit dieser Übernahme wurden
keine TLS-Fehler, Fehler oder Warnungen protokolliert, auch nach erneuten
Webseitenaufrufen. `/ready` antwortete mit HTTP 200; die Connector-Metriken
meldeten vier aktive Tunnelverbindungen und null Anfragefehler.
Öffentliches HTTPS und lokales Traefik-HTTPS lieferten jeweils HTTP/2 200,
TLS-Prüfstatus 0 und die Nginx-Startseite. Die interne HTTP-Rückfallroute
lieferte weiterhin HTTP 200.

Bei dieser Abschlussprüfung war der kind-Knoten `Ready`, die API meldete
`/readyz: ok`, alle acht Namespaces waren `Active` und alle 21 Pods liefen
bereit ohne Neustarts. Alle Deployments, DaemonSets und das Prometheus-
StatefulSet erreichten ihre Soll-Replikas. Die elf Services in `web`,
`monitoring` und `cert-manager` waren `ClusterIP` mit bereiten Endpunkten;
Nginx hatte zwei Endpunkte. Beide Issuer und beide Certificates waren `Ready`.
Es lagen keine Kubernetes-Warning-Events vor.

## cert-manager und TLS am Traefik-Origin

Cloudflare terminiert öffentliches HTTPS. Zusätzlich ist der interne Hop
von `cloudflared` zu Traefik mit HTTPS und vollständiger Zertifikatsprüfung
abgesichert. Traefik nutzt dafür das Let's-Encrypt-Produktionszertifikat.

1. `apps/main.tf` verwaltet den Namespace `cert-manager` und das offizielle
   [cert-manager-Chart v1.21.3](https://cert-manager.io/docs/installation/helm/)
   mit `crds.enabled = true`. Nach dem manuellen Apply waren alle drei Pods
   bereit, alle sechs CRDs registriert und der Webhook im Server-Dry-Run
   funktionsfähig. Auf einem neuen Cluster zuerst das Chart installieren und
   auf CRDs und Webhook warten. Der Kubernetes-Provider braucht die CRDs
   bereits beim Planen von `Issuer` und `Certificate`.
2. Im Namespace `web` verwaltet Terraform das Secret `cloudflare-dns01-token`,
   den [Let’s-Encrypt-Staging-Issuer](https://letsencrypt.org/docs/staging-environment/)
   `letsencrypt-staging` und das Certificate `lab-motion1-de-staging`.
   Der Issuer referenziert das Secret über `apiTokenSecretRef` für
   [DNS-01](https://cert-manager.io/docs/configuration/acme/dns01/cloudflare/).
   Nach dem manuellen Apply (`3 added, 0 changed, 0 destroyed`) waren Issuer
   und Certificate `Ready`, und der ACME-Order war `valid`. DNS-01 hat damit
   funktioniert. Cert-manager speichert das Staging-Zertifikat im Secret
   `lab-motion1-de-staging-tls` für die Ausstellungsprobe.
3. Für Production verwaltet Terraform den Issuer `letsencrypt-production` und
   das Certificate `lab-motion1-de-production`. Beide Umgebungen nutzen das
   vorhandene DNS-01-Secret und dieselbe ACME-Kontaktadresse. Cert-manager
   verwendet für Production die separaten Secrets
   `letsencrypt-production-account` und `lab-motion1-de-production-tls`.
   Beide Issuer und beide Certificates wurden nach dem manuellen
   Production-Apply als `Ready` bestätigt. Das Produktionszertifikat ist
   bis zum 25.02.2027 gültig.
4. Der HTTPS-Entrypoint und der Ingress `nginx-https` aus PR #9 sind angewendet.
   Am 27.11.2026 lieferten lokales HTTPS über Traefik und öffentliches HTTPS
   über Cloudflare jeweils HTTP/2 200 mit der Nginx-Startseite und ohne
   Zertifikatsfehler. OpenSSL bestätigte die Zertifikatskette und den Hostnamen;
   ein absichtlich falscher Prüfhostname wurde abgewiesen. Die bisherige
   lokale HTTP-Route lieferte weiterhin HTTP 200. Nginx war mit zwei Replikas
   bereit, Traefik und cloudflared jeweils mit einer. Beide Issuer und beide
   Certificates waren `Ready`.
5. PR #10 stellte ausschließlich die Tunnelroute auf
   `https://traefik.web.svc.cluster.local:443` um. Im
   [Cloudflare-Provider 5.29.0](https://github.com/cloudflare/terraform-provider-cloudflare/blob/v5.29.0/docs/resources/zero_trust_tunnel_cloudflared_config.md)
   heißt der Block `origin_request`. `origin_server_name` übernimmt
   `lab.motion1.de` aus dem HTTPS-Ingress und stellt damit auch die
   Terraform-Abhängigkeit zu diesem Ingress her. `no_tls_verify = false`
   lässt die Prüfung von Zertifikatskette, Gültigkeit und Hostname aktiv;
   das öffentliche Let's-Encrypt-Zertifikat benötigt keinen eigenen CA-Pool.
   Siehe [Cloudflare-Origin-Parameter](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/origin-parameters/#tls-settings).
   Initialisierung mit unveränderter Lockdatei, Formatprüfung und Validierung
   waren erfolgreich. Provider-Schema und Terraform-Abhängigkeitsgraph wurden
   ebenfalls geprüft. Alle anderen Terraform-Ressourcen sind unverändert.
   Der authentifizierte Plan im vorbereiteten Terminal enthielt ausschließlich
   die Aktualisierung von `cloudflare_zero_trust_tunnel_cloudflared_config.lab`
   (`0 to add, 1 to change, 0 to destroy`). Nach dem Merge bestätigte das manuelle
   Apply genau diese Änderung. Die anschließende Log-, TLS- und HTTP-Prüfung
   war erfolgreich; der Origin-HTTPS-Schritt ist abgeschlossen.

Der HTTP-Entrypoint auf Port 80 und der HTTP-Ingress `nginx` bleiben unverändert
als Rückfallweg erhalten. Ein Rückwechsel erfolgt bewusst über Terraform:
die Tunnel-`service`-URL wieder auf `http://traefik.web.svc.cluster.local:80`
setzen und `origin_request` entfernen, dann den Plan prüfen und das Apply
freigeben. Bei einem TLS-Fehler gibt es keinen automatischen Rückfall auf HTTP.

Für den authentifizierten App-Plan im vorbereiteten Terminal zusätzlich
zu den [Cloudflare-Variablen für den Tunnel](#cloudflare-tunnel) setzen:

| Variable | Zweck |
|---|---|
| `TF_VAR_cloudflare_dns01_api_token` | Separater Cloudflare-Token mit `Zone Read` und `DNS Edit` nur für `motion1.de` |
| `TF_VAR_acme_email` | Kontaktadresse für das ACME-Konto |

Den DNS-01-Token beim Plan und beim späteren Apply über die Umgebung setzen.
`ephemeral` und `data_wo` halten ihn aus Terraform-State und gespeicherten
Plänen heraus. Für den Plan weiterhin einen geschützten Speicherort und
Modus `0600` verwenden, da andere Werte darin sensibel sein können.
Beim Drehen des DNS-01-Tokens `data_wo_revision` erhöhen.

Die Zustände des Production-Issuers und des Certificates lassen sich so prüfen:

```sh
kubectl_lab="${XDG_CACHE_HOME:-$HOME/.cache}/kubernetes-ai-iac/kubectl/v1.35.8/kubectl"
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n web wait --for=condition=Ready issuer/letsencrypt-production --timeout=120s
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n web wait --for=condition=Ready certificate/lab-motion1-de-production --timeout=300s
```

### Lokaler HTTPS-Test für Traefik

Terraform aktiviert zusätzlich `websecure` auf dem internen Traefik-Service
an Port 443. `web` bleibt der Standard-Entrypoint für die bestehende
HTTP-Ingress-Regel. Die neue Ingress-Regel `nginx-https` nutzt ausdrücklich
`websecure`, aktiviert TLS und referenziert `lab-motion1-de-production-tls`.
PR #9 wurde mit `1 to add, 1 to change, 0 to destroy` geplant und anschließend
manuell angewendet. Beide Entrypoints sind verfügbar. Der angewendete
Cloudflare-Tunnel führt seit PR #10 auf HTTPS-Port 443; Port 80 bleibt intern
als Rückfallweg verfügbar.

Im ersten Terminal vom Projektverzeichnis aus:

```sh
kubectl_lab="${XDG_CACHE_HOME:-$HOME/.cache}/kubernetes-ai-iac/kubectl/v1.35.8/kubectl"
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n web rollout status deployment/traefik --timeout=120s
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n web port-forward --address=127.0.0.1 svc/traefik 8080:80 8443:443
```

Im zweiten Terminal HTTPS und die bisherige HTTP-Route prüfen:

```sh
curl --noproxy '*' --fail --show-error --include --resolve lab.motion1.de:8443:127.0.0.1 https://lab.motion1.de:8443/
curl --noproxy '*' --fail --show-error --include -H 'Host: lab.motion1.de' http://127.0.0.1:8080/
```

Beide Aufrufe sollen HTTP 200 und die Nginx-Startseite liefern. `--resolve`
verbindet direkt zum lokalen Port und erhält den Namen `lab.motion1.de` für
SNI und Hostname-Prüfung. curl prüft die Zertifikatskette mit dem lokalen
CA-Speicher. Zusätzlich lässt sich der TLS-Handshake separat prüfen:

```sh
openssl s_client -connect 127.0.0.1:8443 -servername lab.motion1.de -verify_hostname lab.motion1.de -verify_return_error -CApath /etc/ssl/certs </dev/null
```

Am 27.11.2026 ergab die Prüfung `Verify return code: 0 (ok)`; curl meldete
bei lokalem und öffentlichem HTTPS jeweils HTTP/2 200 und TLS-Prüfstatus 0.
Für den öffentlichen Test `curl --fail --show-error --include https://lab.motion1.de/`
verwenden. Port-Forwarding mit `Ctrl+C` beenden.

## Lokales Monitoring

`apps/main.tf` verwaltet den Namespace `monitoring` und das Helm-Release
[`kube-prometheus-stack` 94.1.0](https://github.com/prometheus-community/helm-charts/releases/tag/kube-prometheus-stack-94.1.0).
Das Chart verlangt Kubernetes ab 1.25 und wurde mit Helm 3.20.2 für Kubernetes
1.35.8 gerendert. Es bündelt Prometheus, Prometheus Operator, Grafana, Node
Exporter und kube-state-metrics mit versionierten Images. Alertmanager bleibt
deaktiviert.

Prometheus hält Metriken 24 Stunden vor. Prometheus und Grafana verwenden
temporären Speicher. Auf diesem kind-Cluster bleiben die lokalen Metrik-Endpunkte
von etcd, Controller Manager, Scheduler und kube-proxy unangetastet und werden
nicht abgefragt.

Am 27.11.2026 erstellte der geprüfte Terraform-Plan zwei Ressourcen. Alle fünf
Monitoring-Pods waren bereit und liefen ohne Neustarts. Alle sechs Services
im Namespace `monitoring` und die beiden Scrape-Services in `kube-system`
hatten bereite Endpunkte. Prometheus meldete 12 von 12 aktiven Zielen als `up`
und keine Scrape-Fehler. Prometheus und Grafana antworteten über Port-Forwarding
mit HTTP 200. Grafana konnte die 12 `up`-Zeitreihen aus Prometheus abrufen.
Nginx antwortete über Traefik weiterhin mit HTTP 200 für `lab.motion1.de`.
Die Folgepläne für `apps/` und `cluster/` meldeten keine Änderungen.

Auch nach der Tunnel-Bereitstellung waren alle 12 Prometheus-Ziele `up`.

Nach der Origin-HTTPS-Umstellung am 27.11.2026 waren weiterhin alle zwölf
Scrape-Targets `up` ohne Scrape-Fehler. Prometheus-Readiness und die Oberfläche
(nach regulärer Weiterleitung von `/graph`) antworteten mit HTTP 200.
Grafanas `/login` und `/api/health` lieferten HTTP 200; die Datenbank meldete
`ok`. Beide Dienste wurden über temporäres, an `127.0.0.1` gebundenes
Port-Forwarding geprüft; die Weiterleitungen wurden danach beendet.
Prometheus meldete die aktiven Alerts `Watchdog` und
`PrometheusNotConnectedToAlertmanagers`. Alertmanager ist bewusst deaktiviert;
die bestehende Konfiguration wurde bei dieser Prüfung nicht verändert.

Grafanas Readiness-Prüfung meldete beim Start drei abgelehnte Verbindungen.
Danach war Grafana bereit. Dem Node Exporter fehlen udev-Zusatzdaten im
kind-Knoten. Der `diskstats`-Collector lieferte trotzdem Metriken.

Für den lokalen Zugriff vom Projektverzeichnis aus die Variable in jedem
Terminal setzen und jeweils einen der beiden `port-forward`-Befehle ausführen:

```sh
kubectl_lab="${XDG_CACHE_HOME:-$HOME/.cache}/kubernetes-ai-iac/kubectl/v1.35.8/kubectl"
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n monitoring port-forward --address=127.0.0.1 svc/monitoring-kube-prometheus-prometheus 9090:9090
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n monitoring port-forward --address=127.0.0.1 svc/monitoring-grafana 3000:80
```

Prometheus öffnet sich unter `http://127.0.0.1:9090`, Grafana unter
`http://127.0.0.1:3000`. Beide Services sind `ClusterIP` und haben keinen
Ingress. Für die Anmeldung als `admin` lässt sich das vom Chart erzeugte
Kennwort lokal aus dem Kubernetes-Secret lesen:

```sh
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n monitoring get secret monitoring-grafana -o jsonpath='{.data.admin-password}' | base64 --decode
printf '\n'
```

Helm installiert die Monitoring-CRDs beim ersten Apply. Beim Entfernen des
Releases bleiben die CRDs bis zum vollständigen Cluster-Abbau bestehen.

<a id="kubernetes-metrics-server-vorbereitete-integration"></a>

## Kubernetes Metrics Server

Stand **01.12.2026**: Die Integration auf `feature/metrics-server` ist nach
geprüftem frischem Plan und ausdrücklicher Freigabe bereitgestellt und technisch
abgenommen. Metrics Server und `v1beta1.metrics.k8s.io` liefern CPU-/RAM-Werte.
Der Betreiber hat die sieben initialen CA-Injector-Fehler als vorläufig erklärten
Initialisierungseffekt akzeptiert und die abschließende Dokumentation freigegeben.
Der Meilenstein ist abgeschlossen; **PR #17 bleibt Draft und ungemergt**.
Diese Dokumentationsfortsetzung führt keinen erneuten Apply aus und ändert
keine Konfiguration.

### Funktion, Architektur und Versionen

Metrics Server liest regelmäßig `/metrics/resource` vom authentifizierten
Kubelet-Endpunkt und hält aktuelle CPU-/RAM-Werte im Arbeitsspeicher vor.
`kubectl top` fragt diese über die Aggregation Layer des Kubernetes-API-Servers
ab. CPU wird als Nutzungsrate, RAM als Working Set erfasst. Es gibt keine
historischen Zeitreihen, GPU-Metriken oder zusätzliche Autoscaler. Der bestehende
Prometheus-/Grafana-Stack bleibt für Monitoring und Dashboards zuständig.
Siehe [Resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/).

```text
kubectl top -> Kubernetes API -> HTTPS -> Metrics Server (kube-system)
                                             |
                                             +-> HTTPS -> Kubelet:10250/metrics/resource
```

Beide HTTPS-Verbindungen validieren die jeweilige Zertifikatskette und den
Zielnamen. Service und Pod bleiben clusterintern; kein Ingress, NodePort,
HostNetwork oder Cloudflare-Routing.

`apps/metrics-server.tf` ergänzt die bestehende Konfiguration ohne neue
Provider. Das offizielle [Chart 3.14.0](https://github.com/kubernetes-sigs/metrics-server/releases/tag/metrics-server-helm-chart-3.14.0)
aus `https://kubernetes-sigs.github.io/metrics-server/` enthält Metrics Server
`0.9.0`. Dessen [Kompatibilitätsmatrix](https://github.com/kubernetes-sigs/metrics-server/blob/v0.9.0/README.md#compatibility-matrix)
unterstützt Kubernetes ab 1.34; der Cluster läuft mit 1.35.8. Chart-Archiv und
Multi-Plattform-Image wurden gegen den offiziellen Repository-Index
beziehungsweise Registry-Manifest geprüft. Das Image ist zusätzlich fixiert:

```text
registry.k8s.io/metrics-server/metrics-server:v0.9.0@sha256:d9862115e7c7881280d3d75ca26bda8ffc0fc213315979575bf23ce9826205c0
```

| Einstellung | Bereitgestellter Wert |
|---|---|
| Release / Namespace | `metrics-server` / bestehendes `kube-system` |
| Replikas | 1, passend zum einzelnen kind-Node |
| Service | `ClusterIP`, 443 → Pod-Port 10250 |
| CPU | Request 100m, Limit 500m |
| RAM | Request 200Mi, Limit 256Mi |
| Erfassung | Alle 15 Sekunden, Kubelet-Port aus dem Node-Status |
| Adresswahl | Ausschließlich `Hostname`, passend zum Kubelet-DNS-SAN |
| Kubelet-Vertrauen | Eigene ConfigMap `metrics-server-kubelet-ca`, schreibgeschützt im Pod unter `/etc/kubelet-ca`; `--kubelet-certificate-authority=/etc/kubelet-ca/ca.crt` |
| APIService-TLS | `insecureSkipTLSVerify=false`; cert-manager-injizierte CA |
| Serving-Zertifikat | Chart-eigener SelfSigned-Issuer und Certificate; 90 Tage Laufzeit, Erneuerung 15 Tage vor Ablauf |
| Pod-Sicherheit | Upstream: Non-root, schreibgeschütztes Root-Dateisystem, kein Privilege Escalation, alle Linux-Capabilities entfernt, Seccomp `RuntimeDefault` |
| Probes | Upstream-HTTPS-Liveness `/livez` und Readiness `/readyz` |
| Helm-Schutz | `wait=true`, `atomic=true`, Timeout 300 Sekunden |
| Optionale Komponenten | Addon Resizer, Prometheus-Metrikfreigabe und ServiceMonitor deaktiviert |

Die Requests entsprechen der Upstream-Ausgangskonfiguration; Limits begrenzen
den zusätzlichen Verbrauch im kleinen Cluster. Bei späterem Wachstum anhand
der tatsächlichen Nutzung prüfen, statt diese Werte ungeprüft zu übernehmen.

Das Chart rendert **elf neue direkte Kubernetes-Objekte**: Deployment, Service,
ServiceAccount, zwei ClusterRoles, zwei ClusterRoleBindings, ein RoleBinding,
APIService, Certificate und Issuer. Hinzu kommt die Terraform-ConfigMap.
cert-manager erzeugt danach das zugehörige TLS-Secret und verwaltet dessen
Erneuerung. Es wird keine neue cert-manager-Installation angelegt.

Die Chart-RBAC-Regeln beschränken sich auf erforderliche lesende Zugriffe auf
Nodes/Metriken, Pods, Namespaces und ConfigMaps sowie die Standard-Delegation
für Authentifizierung/Autorisierung. Keine Secrets-Leserechte, Wildcards oder
cluster-admin-Bindung für den Metrics-Server-ServiceAccount. Der neue aggregierte
Metrics-Reader erweitert die Standardrollen `admin`, `edit` und `view` um
lesenden Zugriff auf die Metrics API. Bestehende MCP-Rechte bleiben unverändert.

### kind-TLS: geprüfter Vertrauensweg

Die Vorprüfung fand einen bereiten Node mit Kubelet-Port 10250, aktivierter
Webhook-Authentifizierung und -Autorisierung sowie abgeschalteten anonymen
Zugriffen. Der API-Server besitzt die Aggregation-/Front-Proxy-Konfiguration.
Die bestehende Kubelet-Serving-Kette verwendet eine eigene selbst signierte CA,
nicht die Kubernetes-Cluster-CA. Das Zertifikat enthält den Node-Hostnamen als
DNS-SAN, aber keine IP-SAN. Die Standardverbindung zur InternalIP mit der
Cluster-CA würde deshalb scheitern.

Der Node-Hostname ist bereits aus den vorhandenen Pods über die bestehende
DNS-Konfiguration auflösbar. Die öffentliche Kubelet-CA wurde über den
vertrauenswürdigen lokalen Docker-Zugriff aus dem bestehenden kind-Node gelesen.
Kette und exakter Hostname wurden damit erfolgreich validiert, zusätzlich aus
einem vorhandenen, nicht isolierten Monitoring-Pod. Die anonyme Anfrage an
`/metrics/resource` wurde erwartungsgemäß mit HTTP 401 abgewiesen. Es wurde
kein Test-Pod angelegt und keine bestehende Konfiguration geändert.

Die lokale Datei `apps/metrics-server.auto.tfvars.json` enthält ausschließlich
`metrics_server_kubelet_ca_pem`, ist Git-ignoriert und hat Modus `0600`. Es ist
ein **öffentlicher Vertrauensanker, kein privater Schlüssel**; `sensitive` im
Terraform-Input vermeidet lediglich eine lange PEM-Ausgabe im Plan.
Der folgende Vorbereitungsablauf verwendet Python-Standardbibliothek und
OpenSSL, liest nur öffentliche Zertifikate, prüft sie vor dem lokalen Speichern
und verändert weder Kubelet noch Cluster. Im Projektverzeichnis ausführen:

```sh
python3 - <<'PY'
import json, os, pathlib, re, socket, ssl, subprocess

nodes = json.loads(subprocess.check_output([
    'kubectl', '--kubeconfig=cluster/kubeconfig', 'get', 'nodes', '-o', 'json'
]))['items']
assert len(nodes) == 1, 'Dieses Verfahren gilt für den einzelnen kind-Node.'
node = nodes[0]
addresses = {a['type']: a['address'] for a in node['status']['addresses']}
chain = subprocess.check_output([
    'docker', 'exec', node['metadata']['name'],
    'cat', '/var/lib/kubelet/pki/kubelet.crt'
])
roots = []
for cert in re.findall(
    b'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----', chain, re.S
):
    info = subprocess.check_output([
        'openssl', 'x509', '-noout', '-subject', '-issuer',
        '-ext', 'basicConstraints', '-nameopt', 'RFC2253'
    ], input=cert).decode()
    subject = next(l.split('=', 1)[1] for l in info.splitlines() if l.startswith('subject='))
    issuer = next(l.split('=', 1)[1] for l in info.splitlines() if l.startswith('issuer='))
    if subject == issuer and 'CA:TRUE' in info:
        roots.append(cert.decode() + '\n')
assert len(roots) == 1, 'Eindeutige öffentliche Kubelet-CA erforderlich.'
ca = roots[0]
context = ssl.create_default_context(cadata=ca)
port = node['status']['daemonEndpoints']['kubeletEndpoint']['Port']
with context.wrap_socket(
    socket.create_connection((addresses['InternalIP'], port), timeout=10),
    server_hostname=addresses['Hostname']
):
    pass
path = pathlib.Path('apps/metrics-server.auto.tfvars.json')
values = json.loads(path.read_text()) if path.exists() else {}
values['metrics_server_kubelet_ca_pem'] = ca
with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as stream:
    os.fchmod(stream.fileno(), 0o600)
    stream.write(json.dumps(values, indent=2) + '\n')
print('Öffentliche CA geprüft und lokal gespeichert; keine Clusteränderung.')
PY
```

Nach einem Node-Neuaufbau oder CA-Wechsel diesen Vertrauensanker erneut aus dem
vertrauenswürdigen Node lesen, prüfen und die ConfigMap-Änderung separat planen
und freigeben. Ein neuer Node kann andere Zertifikate/IPs haben. Ein von derselben
CA erneuertes Serving-Zertifikat mit passendem DNS-SAN benötigt keinen neuen
Vertrauensanker. Die bestehende Kubelet-Kette läuft am 27.11.2027 ab; ihre
Erneuerung ist von der automatischen Metrics-Server-Serving-Erneuerung getrennt.
Für mehrere Nodes müssen sämtliche benötigten CAs und die Auflösbarkeit ihrer
Hostnamen neu geprüft werden. Keine CA aus einem ungeprüften Netzwerk-Endpunkt
übernehmen und keine Zertifikatsprüfung zur Fehlerbehebung abschalten.

Auch die Gegenrichtung bleibt gesichert: `tls.type=cert-manager` lässt das
Chart einen eigenen internen Issuer und ein Certificate für
`metrics-server.kube-system.svc` erzeugen. Der vorhandene CA-Injector pflegt
das APIService-`caBundle`. Die Chart-Voreinstellung, die APIService-TLS-Prüfung
zu überspringen, wird ausdrücklich überschrieben. Siehe die offiziellen
[Sicherheitshinweise](https://github.com/kubernetes-sigs/metrics-server/blob/v0.9.0/FAQ.md#how-to-run-metric-server-securely)
und die [Chart-TLS-Vorlage](https://github.com/kubernetes-sigs/metrics-server/blob/metrics-server-helm-chart-3.14.0/charts/metrics-server/templates/certificate.yaml).
Es ist keine TLS-Ausnahme erforderlich oder konfiguriert.

### Vollständige Pläne und Bereitstellung

Vor der Erweiterung meldeten die vollständigen Drift-Pläne von `cluster/`,
`apps/` und `ai/` jeweils Exitcode 0 ohne Änderungen. Die vollständigen
Vorbereitungspläne vom 01.12.2026 ergaben:

| Root | Neu | Geändert | Gelöscht | Exitcode |
|---|---:|---:|---:|---:|
| `cluster/` | 0 | 0 | 0 | 0 |
| `apps/` | 2 | 0 | 0 | 2 |
| `ai/` | 0 | 0 | 0 | 0 |

Geplant waren ausschließlich `helm_release.metrics_server` und
`kubernetes_config_map_v1.metrics_server_kubelet_ca`. Chart-Lint, lokale
Manifestprüfung für Kubernetes 1.35.8, `terraform fmt` und `validate` sind
erfolgreich. Die gerenderten Namen kollidieren nicht mit vorhandenen Objekten.
Die elf Chart-Objekte sind Bestandteile des einen Helm-Releases und erscheinen
nicht als elf separate Terraform-Ressourcen.
Die lokale Lint-/Renderprüfung verwendete Helm CLI 4.3.2. Der bestehende
Terraform-Helm-Provider 3.3.0 verwendet sein eingebettetes Helm 3.20.2; dessen
tatsächlicher Installationslauf ist inzwischen ebenfalls erfolgreich.

Für die genehmigte Bereitstellung wurde ein neuer vollständiger `apps/`-Plan
erstellt, exakt auf diese zwei Neuanlagen ohne Bestandsänderungen/Löschungen
geprüft und unverändert angewendet. Ergebnis: **2 neu, 0 geändert, 0 gelöscht**.
Es gab keine TLS-Ausnahme und keine manuelle Nachbesserung der Konfiguration.
Die anschließenden vollständigen Drift-Pläne ergaben:

| Root nach Apply | Neu | Geändert | Gelöscht | Exitcode |
|---|---:|---:|---:|---:|
| `cluster/` | 0 | 0 | 0 | 0 |
| `apps/` | 0 | 0 | 0 | 0 |
| `ai/` | 0 | 0 | 0 | 0 |

Formatierung und Validierung aller drei Roots sind bestanden. Refresh-Einträge
beschränkten sich auf leere Werte; keine unerwartete Drift. Bestehende
Deployment-/Service-/PVC-/PV-/Ingress-/NetworkPolicy-/Node-Spezifikationen und
UIDs sowie sämtliche vorherigen Pod-UIDs und Neustartzähler blieben gleich.
Nur Metrics Server erhielt einen neuen Pod. Die Ollama-GPU-Zuweisung und die
bestehenden privaten Services blieben erhalten; Website und Open-WebUI-Access-
Schutz funktionierten weiterhin. `labs/kunde-a/` blieb unangetastet.

Für einen neuen vollständigen Plan die Cloudflare-Variablen wie in den anderen
`apps/`-Prüfungen in derselben Shell laden, die bestehenden HTTPS-/AI-Eingaben
beibehalten und die lokale Kubelet-CA-Datei bereitstellen:

```sh
set +x
set -a
source "$HOME/.config/kubernetes-ai-iac/cloudflare.env"
set +a
umask 077
terraform -chdir=apps fmt -check
terraform -chdir=apps validate
terraform -chdir=cluster plan -input=false -detailed-exitcode
terraform -chdir=apps plan -input=false -detailed-exitcode -out=metrics-server.tfplan
terraform -chdir=ai plan -input=false -detailed-exitcode
```

Exitcode 2 war beim Installationsplan die erwartete Änderungsanzeige, kein
Fehler. Im aktuell bereitgestellten Zustand wird für alle drei Roots Exitcode 0
ohne Änderungen erwartet; neue Differenzen vor weiteren Aktionen prüfen.
Pläne, State, lokale Variablen und Protokolle bleiben vertraulich und außerhalb
von Git. Der angewendete Installationsplan ist veraltet und darf nicht erneut
verwendet werden. Jeder weitere Apply benötigt einen frischen geprüften Plan
und eine separate Freigabe.

### Erfolgreiche Live-Abnahme und Messwerte

Die folgenden lesenden Abnahmekommandos wurden am 01.12.2026 erfolgreich
ausgeführt und können zur Betriebskontrolle wiederholt werden:

```sh
kubectl --kubeconfig=cluster/kubeconfig -n kube-system rollout status deployment/metrics-server --timeout=300s
kubectl --kubeconfig=cluster/kubeconfig -n kube-system wait --for=condition=Ready certificate/metrics-server --timeout=180s
kubectl --kubeconfig=cluster/kubeconfig wait --for=condition=Available apiservice/v1beta1.metrics.k8s.io --timeout=180s
kubectl --kubeconfig=cluster/kubeconfig get apiservice v1beta1.metrics.k8s.io
kubectl --kubeconfig=cluster/kubeconfig top nodes
kubectl --kubeconfig=cluster/kubeconfig top pods -A
kubectl --kubeconfig=cluster/kubeconfig top pods -n ai
```

Der Pod `metrics-server-774976fbbb-6tfmn` war bereit und hatte null Neustarts.
Certificate `metrics-server` meldete `Ready=True`, APIService
`v1beta1.metrics.k8s.io` `Available=True`. Aus einem vorhandenen Monitoring-Pod
wurden beide vollständigen Zertifikatsketten und Zielnamen geprüft:

- Metrics Server über `metrics-server.kube-system.svc:443` mit dem tatsächlich
  injizierten APIService-CA-Bundle; `/livez` lieferte HTTP 200. Das ausgelieferte
  Zertifikat stimmte mit dem öffentlichen Serving-Zertifikat von cert-manager
  überein. `insecureSkipTLSVerify` blieb effektiv `false`.
- Kubelet über den Node-Hostnamen und Port 10250 mit der tatsächlichen
  ConfigMap-CA; die absichtlich anonyme Anfrage lieferte erwartungsgemäß HTTP 401.
  Die laufenden Metrics-Server-Argumente und der schreibgeschützte CA-Mount
  bestätigten die aktive Validierung. Die erfolgreichen Metrics-API-Abfragen
  belegten anschließend auch den authentifizierten Scrape-Betrieb.

Das Serving-Zertifikat ist bis **01.03.2027, 09:08:37 CET** gültig; cert-manager
plant die Erneuerung für **14.02.2027, 09:08:37 CET**. Diese Werte beschreiben
das erste ausgestellte Zertifikat und ändern sich bei einer Erneuerung.

**Tatsächliche Momentaufnahme vom 01.12.2026, 09:10:05 CET** aus `kubectl top`:

| Ressource | CPU | RAM |
|---|---:|---:|
| Node `kubernetes-ai-iac-control-plane` | 239m (1 %) | 3565Mi (11 %) |
| `ai/ollama` | 1m | 296Mi |
| `ai/open-webui` | 5m | 725Mi |
| `kube-system/metrics-server` | 3m | 19Mi |
| `monitoring/monitoring-grafana` | 36m | 440Mi |
| `monitoring/prometheus-monitoring-kube-prometheus-prometheus-0` | 13m | 312Mi |

`top nodes`, `top pods -A` und `top pods -n ai` lieferten numerische Werte;
die Cluster-Abfrage enthielt 28 laufende Pods. Die vollständige unveränderte
Ausgabe liegt lokal in `metrics-live-acceptance.tfplan.txt`, Git-ignoriert und
mit Modus `0600`; die Tabelle zeigt einen Auszug. `1000m` entspricht einem
CPU-Kern, `Mi` einem MiB; RAM ist der gemeldete Working Set. Es sind aktuelle
Nutzungswerte, keine Requests/Limits oder Last-/Inferenzbenchmarks. Für die
Abnahme wurden keine Modelle geladen oder Inferenzanfragen gestartet.
Bereits abgeschlossene Pull-Job-Pods liefern erwartungsgemäß keine aktuellen
Nutzungsmetriken.

### Sieben initiale CA-Injector-Fehler und Nachkontrolle

Während der initialen Zertifikatsbereitstellung protokollierte der vorhandene
CA-Injector sieben Fehler der Stufe `E`. Die Zeitangaben unten sind CET;
Millisekunden wurden aus den präziseren Log-Zeitstempeln gekürzt:

| Zeitpunkt am 01.12.2026 | Beobachtung |
|---|---|
| 09:08:36.922 | `unable to fetch associated certificate`: Certificate `kube-system/metrics-server` nicht gefunden |
| 09:08:36.931 | Derselbe Certificate-Befund |
| 09:08:36.938 | `unable to fetch associated secret`: Secret `kube-system/metrics-server` nicht gefunden |
| 09:08:36.943 | Derselbe Secret-Befund |
| 09:08:36.948 | Derselbe Secret-Befund |
| 09:08:36.956 | Derselbe Secret-Befund |
| 09:08:36.992 | Derselbe Secret-Befund |
| 09:08:37 | Certificate `Ready=True`, laut `lastTransitionTime` |
| 09:09:07 | APIService `Available=True`, Grund `Passed`, Meldung `all checks passed` |
| 09:57:00 | Erneute Live-/Logkontrolle: weiterhin bereit; keine zugehörigen Fehler seit Zertifikatsbereitschaft |

Die sieben Fehler lagen in einem Fenster von rund 70 Millisekunden. Ihr
Inhalt und der anschließende Verlauf passen zur asynchronen Initialbereitstellung
beziehungsweise Sichtbarkeit von Certificate und Secret. Der Betreiber hat
dies als **vorläufig erklärten Initialisierungseffekt** akzeptiert; damit wird
keine darüber hinausgehende Ursachenanalyse behauptet.

cert-manager protokollierte außerdem vier `I`-Meldungen zum automatischen
Wiedereinreihen wegen optimistischer Sperrkonflikte, keine Fehler der Stufe `E`.
Der CA-Injector holte die Bereitstellung ohne Eingriff nach. Seit `Ready=True`
um 09:08:37 CET bis zur Nachkontrolle um 09:57 CET wurden keine weiteren
zugehörigen Fehler gefunden. Die Metrics-Server-Logs enthielten keine Scrape-,
TLS- oder sonstigen Fehler. Pod-Bereitschaft, null Neustarts, Zertifikat und
APIService wurden bei der Nachkontrolle erneut bestätigt.

Die Erstprüfung stoppte wegen der vorgegebenen Fehlergrenze vor den
Dokumentationsänderungen. Nach Annahme des Anlaufbefunds wurde ausschließlich
die Dokumentation fortgesetzt: keine Fehlerbehebung, Konfigurationsänderung,
TLS-Abschaltung und kein erneuter Apply. Der Meilenstein „Monitoring &
Observability: Kubernetes Metrics Server“ ist abgeschlossen; ein Merge von
PR #17 ist weiterhin nicht freigegeben.

<a id="gpu-monitoring-vorbereiteter-host-exporter"></a>

## GPU Monitoring: privater Host-Exporter

Stand **01.12.2026**: Host-Installation, eingeschränkter Dienst und private
Netzwerkgrenze sind abgenommen. Der separat freigegebene Terraform-Apply hat
exakt eine ScrapeConfig ergänzt. Prometheus erfasst die GPU automatisch; drei
aufeinanderfolgende Scrapes und frische NVML-Sammlungen sind bestanden. Keine
Firewall-/Berechtigungsänderungen, zusätzlichen Dashboards oder GPU-Allokationen;
PR #18 wurde nach erfolgreicher Abschlussprüfung gemergt (`83fda9b`).

### Architektur und Abgrenzung

Der bestehende einzelne kind-Node verwendet CDI-CRI; Ollama hält dessen einzige
`nvidia.com/gpu`-Zuweisung. Ein zusätzlicher Pod ohne Zuweisung erhält darüber
keine GPU-Gerätefreigabe. Die zunächst betrachtete privilegierte Pod-Variante
wurde vom Betreiber verworfen. Ein GPU Operator, Runtime-/Treiber-/CDI-Wechsel,
Sharing-Konfiguration oder Eingriff in Ollama ist nicht Bestandteil dieses PRs.

Stattdessen läuft der Dienst auf dem Linux-Mint-Host und liest die
vorhandene Treiberbibliothek `libnvidia-ml.so.1`. Es wird keine GPU-Ressource in
Kubernetes angefordert, freigegeben oder neu zugewiesen. Die Werte beschreiben
die physische Host-GPU einschließlich anderer Host-Anwendungen, keine
ausschließlich Ollama zugeordneten Messungen. Per-Prozess-Erfassung ist aus.

```text
Prometheus-Pod -> privates kind-Docker-Netz -> Host-Gateway:9835
                                             |
                              bridge-gebundener systemd-Socket
                                             |
                          unprivilegierter Host-Exporter -> NVML
```

`apps/gpu-monitoring.tf` ergänzt nur einen `ScrapeConfig` im bestehenden
Namespace `monitoring`. Der vorhandene Prometheus selektiert diese CRD bereits
mit `release=monitoring`; sein Helm-Release bleibt unverändert. Es werden keine
Pods, Services, Endpoints, RBAC-Regeln, NetworkPolicies, Ingresses oder Grafana-
Dashboards ergänzt. Siehe [ScrapeConfig für externe Ziele](https://prometheus-operator.dev/docs/developer/scrapeconfig/).

### Verifiziertes Release und lokale Voraussetzungen

Verwendet wird das Open-Source-Projekt
[`utkuozdemir/nvidia_gpu_exporter` v2.0.0](https://github.com/utkuozdemir/nvidia_gpu_exporter/releases/tag/v2.0.0),
nicht ein NVIDIA-DCGM-Container. Das offizielle Linux-x86_64-Release-Artefakt
dieses Projekts stammt direkt aus dessen GitHub-Release. Für einen Host-Prozess
wird kein Container-Image benötigt; stattdessen sind Archiv und Binary fixiert:

```text
Archiv: nvidia_gpu_exporter_2.0.0_linux_x86_64.tar.gz
SHA256: 8305b3d92261b730f9c2980be114c957e374a526b8e217baf229bcc42ae26249
Binary: 6dd173626fe92ba5197a0aa0f9f69d1a2df21c207f3cf3530eb11bbaf96bb894
checksums.txt: e3f40bbba98310b643975c5ba709b0e991ab074d940fa4c5fd1452f0f55eb93f
```

Das Archiv stimmt mit `checksums.txt` und dem SHA-256-Asset-Digest der offiziellen
GitHub-Release-API überein. Das extrahierte Binary meldet Version 2.0.0 und
Revision `e1f17c9567c2ee570e72e125fdd10dbcaf31b93e`. Der lokale Host ist Linux
Mint 22.3 x86_64 mit glibc 2.39, systemd 255 und NVIDIA-Treiber 580.178.04;
das native Artefakt benötigt mindestens glibc 2.34.

Eine Sigstore-/Build-Provenance-Verifikation wird nicht behauptet: Die
vorhandene GitHub CLI 2.45 kennt `gh attestation` noch nicht, und es wurde kein
weiteres Prüfwerkzeug installiert. Die festgeschriebenen SHA-256-Prüfungen sind
erfolgreich. Die zusätzlichen Signatur-/Provenance-Verfahren beschreibt die
[Upstream-Installationsanleitung](https://github.com/utkuozdemir/nvidia_gpu_exporter/blob/v2.0.0/docs/INSTALL.md#verifying-what-you-downloaded).

### Dienstkonto, Geräte und Netzwerkgrenze

| Einstellung | Bereitgestellte Konfiguration |
|---|---|
| Benutzer / Gruppe | Eigener Systembenutzer und private Gruppe `nvidia-gpu-exporter`, ohne Home oder Login-Shell |
| GPU-Zugriff | `DevicePolicy=closed`, nur `/dev/nvidia0` und `/dev/nvidiactl` mit `rw`, kein `m` und kein UVM |
| Aktuelle Dateirechte | Beide Geräte sind auf diesem Host `root:root`, Modus `0666`; keine Zusatzgruppe nötig |
| Privilegien | Keine Capabilities, `NoNewPrivileges=yes`, kein sudo, keine Docker-/Video-Gruppenmitgliedschaft |
| Prozessschutz | Schreibgeschütztes Dateisystem, geschütztes Home/Kernel/cgroups, privates `/tmp`, versteckte fremde Prozesse, Syscall-Filter |
| Ressourcen | CPUQuota 20 % eines Kerns, MemoryHigh 96 MiB, MemoryMax 128 MiB, TasksMax 64, GOMAXPROCS 2 |
| Sammlung | Native NVML, Hintergrundintervall 15 s, Timeout 5 s; keine Compute-/Graphics-Prozessmetriken, kein PCIe-Throughput-Profiling oder pprof |
| Listener | Nur IPv4-Gateway der vorhandenen kind-Bridge, aktuell `172.20.0.1:9835` |
| Interface | `BindToDevice` auf der aus Docker ermittelten kind-Bridge, kein Wildcard-/LAN-/IPv6-Listener |
| Dienstnetz | Eigener Netzwerk-Namespace, nur AF_UNIX-Neuanlage; TCP-Socket wird von systemd geerbt |
| Prometheus | HTTP `/metrics`, alle 30 s, Scrape-Timeout 10 s, auf benötigte Telemetrie-/Statusserien begrenzt |

Die NVML-Bibliothek benötigt Read/Write-Öffnungen für Treiber-ioctls. `rw` ist
deshalb erforderlich und keine Behauptung einer rein lesenden Geräte-Sandbox.
Der Dienst ist unprivilegiert und konfiguriert nur Telemetrie; Linux bietet hier
keine eigene, ausschließlich auf NVML-Abfragen begrenzte Device-Datei. Geräte-
Modi, Eigentümer, udev-Regeln und Treiber werden nicht verändert. Bei anderen
Dateirechten stoppt die Vorbereitung; dann bestehende Gruppenrechte gesondert
prüfen, keine pauschalen Rechte vergeben. Die tatsächliche Ausführung unter
diesem Dienstkonto und die live gemeldeten Sandbox-Einstellungen wurden
abgenommen; die Prüfgrenzen stehen im Abnahmeabschnitt unten.

Die Socket-Unit bindet sowohl die konkrete Gateway-IP als auch das Bridge-
Interface. `BindToDevice` nutzt `SO_BINDTODEVICE` und verknüpft die Unit mit dem
Netzwerkgerät; bei dessen Wegfall wird der Socket gestoppt. Es gibt keinen
Fallback auf `0.0.0.0`, die LAN-Adresse oder IPv6. Socket-Aktivierung erlaubt dem
Dienst, den TCP-Listener trotz eigenem Netzwerk-Namespace und verbotener
IP-Socket-Neuanlage zu bedienen. Siehe [systemd.socket](https://www.freedesktop.org/software/systemd/man/255/systemd.socket.html#BindToDevice=)
und [RestrictAddressFamilies](https://www.freedesktop.org/software/systemd/man/255/systemd.exec.html#RestrictAddressFamilies=).

Es werden keine globalen Firewall- oder Routing-Regeln angelegt. Der Schutz
basiert auf dem gebundenen Interface und Listener, nicht auf einer neu
konfigurierten Host-Firewall oder BPF-IP-Filterregel. Andere Teilnehmer im
gleichen vertrauenswürdigen kind-Netz können ebenfalls scrapen; es gibt dort
kein zusätzliches HTTP-Login/TLS. Linux Mint meldet für systemd
`-BPF_FRAMEWORK`; die Konfiguration verlässt sich deshalb nicht auf
`IPAddressAllow`/`IPAddressDeny`. Das vorhandene Docker-Netz bleibt unverändert,
einschließlich seiner ausgehenden Internetverbindungen.

### Reproduzierbare Vorbereitung ohne Installation

Vom Repository-Root aus als normaler Benutzer ausführen, **ohne sudo**:

```sh
gpu_exporter_stage="$HOME/.cache/kubernetes-ai-iac/gpu-monitoring/2.0.0"
python3 host/gpu-monitoring/prepare.py \
  --output-dir "$gpu_exporter_stage" --write-terraform-input
```

Das Skript prüft Architektur/glibc, vorhandene Geräte, Docker-Netz und Gateway,
lädt das fixierte Archiv und die fixierte Prüfsummenliste, prüft zusätzlich den
Binary-Hash und extrahiert ausschließlich Binary und Lizenz. Im benutzereigenen
Staging-Verzeichnis mit Modus `0700` entstehen die geprüften Dateien, kopierte
Dienst-/sysusers-Konfiguration, die gerenderte Socket-Unit und `verified.json`.
Es führt nur den Versionsaufruf des Exporters aus, keinen Listener oder Collector.
Ein manipuliertes Cache-Artefakt führt zum Abbruch, nicht zu stiller Übernahme.

`--write-terraform-input` schreibt ausschließlich die öffentliche Gateway-IP
nach `apps/gpu-monitoring.auto.tfvars.json`, Git-ignoriert und mit Modus `0600`.
Bestehende andere Schlüssel der Datei bleiben erhalten. Nach einem Neuaufbau
des kind-Netzes müssen Interface, Socket und Terraform-Ziel gemeinsam neu
ermittelt, geprüft und separat freigegeben werden. Eine veraltete Bridge darf
nicht durch einen Wildcard-Listener ersetzt werden.

### Reproduzierbare Installation und Aktivierung

Die folgenden Befehle dokumentieren die inzwischen separat genehmigte und vom
Betreiber durchgeführte lokale Installation. Bei einer erneuten Installation
vorher Freigabe und Voraussetzungen prüfen; die laufende Installation für eine
Abnahme nicht erneut überschreiben. Staging mit dem geprüften Repository-Stand
erzeugen und vor dem Installieren den Hash prüfen:

```sh
gpu_exporter_stage="$HOME/.cache/kubernetes-ai-iac/gpu-monitoring/2.0.0"
printf '%s  %s\n' \
  '6dd173626fe92ba5197a0aa0f9f69d1a2df21c207f3cf3530eb11bbaf96bb894' \
  "$gpu_exporter_stage/nvidia_gpu_exporter" | sha256sum --check

sudo systemd-sysusers "$(pwd)/host/gpu-monitoring/nvidia-gpu-exporter.sysusers.conf"
sudo install -d -o root -g root -m 0755 /usr/local/libexec/nvidia-gpu-exporter/2.0.0
sudo install -o root -g root -m 0755 "$gpu_exporter_stage/nvidia_gpu_exporter" /usr/local/libexec/nvidia-gpu-exporter/2.0.0/nvidia_gpu_exporter
sudo install -o root -g root -m 0644 "$gpu_exporter_stage/LICENSE" /usr/local/libexec/nvidia-gpu-exporter/2.0.0/LICENSE
sudo install -o root -g root -m 0644 "$gpu_exporter_stage/nvidia-gpu-exporter.service" /etc/systemd/system/nvidia-gpu-exporter.service
sudo install -o root -g root -m 0644 "$gpu_exporter_stage/nvidia-gpu-exporter.socket" /etc/systemd/system/nvidia-gpu-exporter.socket
sudo systemctl daemon-reload
```

Nach gesonderter Aktivierungsfreigabe, wie bei dieser Installation erfolgt:

```sh
sudo systemctl enable --now nvidia-gpu-exporter.socket
```

Nur den Socket aktivieren; der erste Zugriff startet den zugehörigen Dienst.
Zunächst Gerätelesbarkeit, Dienstkonto, private Listener-Bindung und Ausgabe aus
dem kind-Netz abnehmen. Erst danach einen frischen vollständigen Terraform-Plan
für die Prometheus-Anbindung freigeben. Ein Apply vor laufendem Exporter würde
einen nicht erreichbaren Scrape-Target erzeugen. Das Betriebssystempaket wird
bewusst nicht verwendet, weil es laut Upstream den Dienst automatisch startet.

### Metriken und wiederholbare Abnahme

Der vorhandene Treiber liefert laut read-only-`nvidia-smi` die benötigten
Auslastungs-, VRAM-, GPU-Temperatur-, Leistungs- und Taktwerte. Speichertemperatur,
ECC und MIG lieferten `N/A`; dafür werden keine Nullwerte erfunden. Die
[v2.0.0-Metriknamen und Einheiten](https://github.com/utkuozdemir/nvidia_gpu_exporter/blob/v2.0.0/docs/METRICS.md)
wurden für die ScrapeConfig geprüft:

| Messung | Serie / Prüfung |
|---|---|
| Auslastung | `nvidia_smi_utilization_gpu_ratio`, endlich und zwischen 0 und 1 |
| VRAM | `nvidia_smi_memory_used_bytes` und `nvidia_smi_memory_total_bytes`, 0 ≤ benutzt ≤ gesamt |
| GPU-Temperatur | `nvidia_smi_temperature_gpu`, Grad Celsius, gegen aktuelle Treiberabfrage plausibilisieren |
| Leistungsaufnahme | `nvidia_smi_power_draw_watts`, Watt, endlich und nicht negativ |
| Taktrate | `nvidia_smi_clocks_current_sm_clock_hz` und `nvidia_smi_clocks_current_memory_clock_hz`, Hertz; Vergleich mit `nvidia-smi` nach Division durch 10⁶ |
| Kollektor | `nvidia_smi_last_collect_success=1`, `nvidia_smi_nvml_return_code=0`, frischer `nvidia_smi_last_collect_success_timestamp_seconds` |

Nichtnumerische/nichtendliche Abfragewerte werden im geprüften Upstream-Code
nicht als reguläre numerische Samples ausgegeben. Die zusätzliche Allowlist
nimmt keine ECC-/MIG-/Speichertemperatur-Serien auf. Trotzdem muss die Live-
Abnahme jede benötigte Serie auf Vorhandensein, Endlichkeit und Plausibilität
prüfen: `up=1` oder ein erfolgreicher Kollektor allein beweist nicht sämtliche
Feldunterstützung. Keine Ersetzung fehlender Werte durch `0` oder
`or vector(0)`, kein Demo-Backend und keine Annahme aus bloßen Feldnamen.
Die tatsächlich gelieferten Werte unter dem Dienstkonto und nach Prometheus-
Übernahme sind im folgenden Abnahmeprotokoll dokumentiert.

Zur wiederholbaren Prüfung nach Aktivierung, mit der IP aus der lokalen Variablendatei:

```sh
gpu_exporter_gateway="$(python3 -c 'import json; print(json.load(open("apps/gpu-monitoring.auto.tfvars.json"))["gpu_exporter_host_address"])')"
docker exec kubernetes-ai-iac-control-plane curl --fail --max-time 10 "http://$gpu_exporter_gateway:9835/metrics"
systemctl status nvidia-gpu-exporter.socket nvidia-gpu-exporter.service
systemctl show nvidia-gpu-exporter.service -p User -p Group -p DevicePolicy -p DeviceAllow -p CapabilityBoundingSet -p NoNewPrivileges
ss -ltn 'sport = :9835'
```

Listener ausschließlich an der Gateway-IP und mit `SO_BINDTODEVICE` zur
kind-Bridge prüfen; Zugriffe über LAN/andere Interfaces müssen scheitern, auch
bei einem Test gegen die Gateway-IP von dort. Tatsächliche Erreichbarkeit aus
dem Prometheus-Pod, Sandbox-Verträglichkeit, Gerätefreigaben und Logs sind
Live-Abnahmekriterien; die bestandenen Prüfungen sind unten dokumentiert. Ohne Inferenzlast oder
GPU-Freigabe durch Ollama die Grundwerte mit einer aktuellen Treiberabfrage
vergleichen. NVML-Messzugriffe können den GPU-Idle-Energiezustand beeinflussen;
ein Performance-/Leistungsaufnahme-Nachweis wird nicht behauptet.

Nach dem separat genehmigten ScrapeConfig-Apply in Prometheus prüfen:

```promql
up{job="nvidia-gpu-host"} == 1
nvidia_smi_last_collect_success{job="nvidia-gpu-host"} == 1
nvidia_smi_nvml_return_code{job="nvidia-gpu-host"} == 0
time() - nvidia_smi_last_collect_success_timestamp_seconds{job="nvidia-gpu-host"} < 60
```

Danach die Serien aus der Tabelle prüfen. Bestehende Targets, Ollama-/Open-
WebUI-Pods, deren PVCs und die einzige GPU-Zuweisung müssen erhalten bleiben.
Für ein späteres Stoppen zuerst ScrapeConfig nach geprüftem Plan entfernen,
dann Socket und Dienst stoppen; keine Treiber-, CDI- oder GPU-Zuweisung ändern.

### Geprüfte Pläne und Umfang

Die Ausgangspläne aller drei Roots waren driftfrei. `fmt` und `validate` sind
erfolgreich; die frischen vollständigen Pläne unmittelbar vor dem freigegebenen
Apply enthielten ausschließlich:

| Root | Neu | Geändert | Gelöscht | Exitcode |
|---|---:|---:|---:|---:|
| `cluster/` | 0 | 0 | 0 | 0 |
| `apps/` | 1 | 0 | 0 | 2 |
| `ai/` | 0 | 0 | 0 | 0 |

Die eine Neuanlage ist `kubernetes_manifest.gpu_host_scrape`. Die Service- und
Socket-Konfiguration wird nicht durch Terraform auf dem Host installiert.
systemd-Parserprüfung, sysusers-`--dry-run`, Offline-Sicherheitsanalyse
(Expositionswert 1,1) und Ablehnung eines manipulierten Artefakt-Caches sind
bestanden. Für die Parserprüfung wurde ausschließlich in einer temporären Kopie
`ExecStart` auf das gestagte Binary gesetzt; der produktive Pfad im Repository
blieb unverändert. Kein Helm-Chart ist Bestandteil dieses Host-Ansatzes;
Helm-Lint ist daher nicht anwendbar.

Die Konfiguration und die Anleitung liegen unter `host/gpu-monitoring/`.
Keine Binary, kein State, kein Plan, keine lokalen Eingaben oder Raw-Logs werden
committet. `labs/kunde-a/` bleibt unangetastet. Die getrennten Freigaben für
Host-Installation, Aktivierung und Prometheus-Apply wurden erteilt und umgesetzt;
PR #18 wurde anschließend nach erfolgreichen Abschlussprüfungen gemergt.

### Host-Abnahme am 01.12.2026

Der Betreiber bestätigte die Installation der geprüften Dateien, die Anlage des
Dienstkontos und den aktiven Socket. Der erste Scrape aus dem bestehenden
kind-Node startete den Dienst um **13:04:37 CET**. Vor dem ersten asynchronen
Sammelzyklus war der Cache noch leer; anschließend waren
`nvidia_smi_last_collect_success=1` und `nvidia_smi_nvml_return_code=0`.
Installierte Units und Binary stimmen mit den vorbereiteten Dateien und dem
fixierten Binary-SHA-256 überein.

| Sicherheitsprüfung | Tatsächlicher Befund |
|---|---|
| Prozesskonto | UID/GID 983, ausschließlich eigene Gruppe; kein Login und keine zusätzlichen Gruppen |
| Kernel-Prozessstatus | Effektive, begrenzende und Ambient-Capabilities leer; `NoNewPrivs=1`, Seccomp-Modus 2 |
| Live-systemd-Einstellungen | `DevicePolicy=closed`, nur `/dev/nvidia0` und `/dev/nvidiactl` mit `rw`; `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `ProtectSystem=strict` |
| Sicherheitsanalyse | `systemd-analyze security`: Expositionswert 1,1, Bewertung OK; kein Beweis vollständiger Isolation allein durch den Score |
| Tatsächlicher Listener | `172.20.0.1%br-766ff997b3eb:9835`, kein Wildcard-, LAN- oder IPv6-Listener |
| Positivtests | HTTP 200 aus kind-Node und tatsächlicher Netzwerk-Namespace des bestehenden Prometheus-Pods, Quell-IP `10.244.0.6` |
| Negativtests | IPv4-/IPv6-Loopback und Host-LAN-Adresse verweigern die Verbindung; Gateway-Zugriffe über erzwungenes Loopback-/LAN-Interface laufen in den Timeout |
| Betriebszustand | Dienst aktiv, null Neustarts und keine WARN-/ERROR-Logeinträge |

Das Prometheus-Image enthält keine Shell. Der Netzwerktest verwendete deshalb
die bestehenden Werkzeuge des kind-Nodes mit `nsenter` in die Netzwerk-Namespace
des tatsächlichen Prometheus-Prozesses. Kein Test-Pod oder Image wurde ergänzt.
Die Negativtests waren lokale, an Interfaces gebundene Tests; ein physisch
separater LAN-Client wurde nicht verwendet. Die Namespace-Inode des Host-
Dienstprozesses war für den Operator nicht lesbar; `PrivateNetwork` wurde über
die Live-systemd-Konfiguration geprüft. Ein zusätzlicher Versuch, ein gesperrtes
Gerät zu öffnen, erfolgte nicht. Geräte-Modi und Sicherheitsgrenzen blieben
unverändert.

Der direkte Messvergleich um **13:07:41 CET** verwendete einen 4,12 Sekunden
alten Exporter-Sample:

| Messgröße | Host-Exporter | `nvidia-smi` |
|---|---:|---:|
| GPU-Auslastung | 26 % | 32 % |
| VRAM belegt / gesamt | 885,438 / 12.288 MiB | 886 / 12.288 MiB |
| GPU-Temperatur | 54 °C | 54 °C |
| Leistungsaufnahme | 23,687 W | 23,48 W |
| SM-Takt | 652 MHz | 577 MHz |
| Speichertakt | 810 MHz | 810 MHz |

Um **13:10:05 CET** belegte der Dienst 19,31 MiB RAM, Spitze 20,15 MiB; seit
Start waren 0,670 CPU-Sekunden verbraucht. Im kurzen 10-Sekunden-Fenster lag die
mittlere CPU-Nutzung bei 0,113m. Das ist eine Leerlaufbeobachtung, kein Benchmark.
Zwei optionale NVML-Einstiegspunkte für BBXTime/GPUUptime fehlen im Treiber und
werden als INFO gemeldet; entsprechende Metriken bleiben aus. Speichertemperatur,
ECC und MIG sind nicht unterstützt und werden nicht als gültige Nullwerte
interpretiert.

### Prometheus-Bereitstellung und Live-Abnahme am 01.12.2026

Die frischen vollständigen Pläne erfüllten exakt die Freigabe: `cluster/` und
`ai/` ohne Änderungen, `apps/` ausschließlich
`kubernetes_manifest.gpu_host_scrape` neu. Der gespeicherte vollständige apps-
Plan wurde ohne Targeting angewendet: **1 added, 0 changed, 0 destroyed**.
Cloudflare-Variablen wurden aus der lokalen Datei in derselben Shell geladen;
Werte und Plan-/State-Dateien bleiben außerhalb von Git.

| Ereignis | Zeit (CET) / Ergebnis |
|---|---|
| ScrapeConfig angelegt | 13:56:21, `monitoring/nvidia-gpu-host`, Label `release=monitoring` |
| Automatische Konfigurationsübernahme | 13:57:32, Operator und vorhandener Config-Reloader; kein manueller Reload oder Pod-Neustart |
| Erster geprüfter Scrape | 13:57:52, Target UP, NVML-Sammlung erfolgreich |
| Zweiter geprüfter Scrape | 13:58:22, Target UP, NVML-Sammlung erfolgreich |
| Dritter geprüfter Scrape | 13:58:52, Target UP, NVML-Sammlung erfolgreich |
| Abschlussprüfung | 13:59:21, 13/13 Targets UP; alle zwölf bisherigen Targets unverändert vorhanden und ohne Scrape-Fehler |

Über PromQL wurden alle **elf** erlaubten Telemetrie-/Statusserien einzeln auf
Vorhandensein und Endlichkeit geprüft: GPU-Information, Auslastung, benutzter
und gesamter VRAM, GPU-Temperatur, Leistungsaufnahme, SM-/Speichertakt sowie
Kollektor-Erfolg, Erfolgszeitstempel und NVML-Rückgabecode. Jeder Scrape hatte
`up=1`, Sammlungserfolg 1 und Rückgabecode 0. Die drei Scrape-Zeitstempel sowie
die drei Kollektor-Erfolgszeitstempel unterschieden sich jeweils; das Alter der
Sammlung bei der Abfrage lag bei **21,06 / 18,18 / 20,47 Sekunden**, unter 60 s.
Es wurden genau die elf freigegebenen `nvidia_smi_*`-Serien aufgenommen.

Plausibilitätsgrenzen: Auslastung 0–1, 0 ≤ belegter VRAM ≤ exakt 12 GiB,
Temperatur zwischen 0 und 120 °C, nichtnegative Leistung sowie positive Takte.
Leistung und Takte lagen innerhalb der gegen `nvidia-smi` geprüften Grenzen
(170 W Power-Limit, maximal 2.100 MHz SM und 7.501 MHz Speicher, mit 15 % bzw.
10 % Prüftoleranz). Keine fehlenden oder nichtendlichen Werte wurden ersetzt.

Der letzte PromQL-Vergleich wurde um **13:58:58 CET** abgefragt; sein Scrape
stammt von 13:58:52 CET:

| Messgröße | Prometheus | Aktuelles `nvidia-smi` |
|---|---:|---:|
| GPU-Auslastung | 29 % | 25 % |
| VRAM belegt / gesamt | 826,563 / 12.288 MiB | 819 / 12.288 MiB |
| GPU-Temperatur | 46 °C | 46 °C |
| Leistungsaufnahme | 22,942 W | 22,58 W |
| SM-Takt | 735 MHz | 540 MHz |
| Speichertakt | 810 MHz | 810 MHz |

In den drei Zyklen lagen die Prometheus-Werte bei 29–32 % GPU-Auslastung,
817,625–826,563 MiB VRAM, 46–47 °C und 22,706–23,175 W. Exporter sammelt alle
15 s, Prometheus scrapt alle 30 s; die nachfolgende Treiberabfrage ist daher
nicht zeitgleich. Desktop und andere Host-Anwendungen können Werte zwischen
den Messungen verändern. Dies ist ein Plausibilitätsvergleich der gesamten
GPU, kein neuer Ollama-Inferenz- oder Performance-Test.

Die bestehenden **50 Ressourcen-Spezifikationen und UIDs** sowie **31 Pods samt
UIDs und Neustartzählern** blieben identisch. Ollama und Open WebUI sind bereit;
Open-WebUI-Health meldet Erfolg, Ollamas API liefert die drei unveränderten
Modelldigests. Beide 10-GiB-PVCs bleiben `Bound`; Ollama hält weiterhin als
einziger Pod Request und Limit `nvidia.com/gpu: 1`. Es wurden keine Testchats
oder Modelländerungen erzeugt. Eine erneute angemeldete Browser-Abnahme war
nicht Bestandteil dieser Telemetrieprüfung.

Der Exporter blieb ohne Neustarts und ohne WARN-/ERROR-Logs aktiv. Bei der
Abschlussprüfung: 20,62 MiB RAM, Spitze 21,80 MiB, zehn Tasks und insgesamt
5,555 CPU-Sekunden seit Dienststart, innerhalb der unveränderten Limits.
Prometheus meldet erfolgreichen automatischen Reload und unveränderte Startzeit.

Abschließende vollständige Pläne, `fmt -check` und `validate` sind für alle
drei Roots erfolgreich:

| Root | Neu | Geändert | Gelöscht | Plan-Exitcode |
|---|---:|---:|---:|---:|
| `cluster/` | 0 | 0 | 0 | 0 |
| `apps/` | 0 | 0 | 0 | 0 |
| `ai/` | 0 | 0 | 0 | 0 |

Die bekannten Refresh-Normalisierungen leerer Provider-Felder (`null` gegenüber
`{}`/`[]`) waren schon in den geprüften Vorplänen enthalten und erzeugen keine
geplanten Infrastrukturänderungen. Nach dem Apply meldet auch der apps-Refresh
keine Differenz mehr. Kein weiterer Apply, keine Firewall-/Berechtigungsänderung,
keine zusätzlichen Dashboards und kein Merge wurden durchgeführt. Damit ist der
GPU-Monitoring-Meilenstein bereitgestellt und abgenommen. Die abschließende
Merge-Prüfung bestätigte alle 13 Targets UP und vollständige Pläne ohne geplante
Änderungen; PR #18 wurde freigegeben und mit `83fda9b` gemergt.

## Grafana AI Infrastructure Dashboard

Stand **01.12.2026**: Das eigene Dashboard ist als JSON versioniert und über
die Terraform-ConfigMap bereitgestellt. Die getrennt freigegebene
Darstellungsaktualisierung aus `c4a4e5b` läuft als **Dashboard-Version 2**; die
automatische Provisionierung, sämtliche Panels und Live-Abfragen sind technisch
geprüft. **Die persönliche visuelle Abnahme ist am 01.12.2026 erfolgreich
abgeschlossen. Der Meilenstein ist abgenommen; ein Merge ist noch nicht
freigegeben.**

### Dateien und vorhandene Provisionierung

| Bestandteil | Konfiguration |
|---|---|
| Dashboard | `dashboards/ai-infrastructure.json`, Titel **AI Infrastructure**, stabile UID `ai-infrastructure` |
| Terraform | `apps/grafana-ai-dashboard.tf`, ausschließlich `kubernetes_config_map_v1.grafana_ai_dashboard` |
| ConfigMap | `monitoring/grafana-ai-infrastructure-dashboard`, Label `grafana_dashboard=1`, Datenschlüssel `ai-infrastructure.json` |
| Datenquelle | Bestehendes Prometheus, UID `prometheus`; keine neue Datasource und keine API-Zugangsdaten im Dashboard |
| Bestehender Sidecar | `grafana-sc-dashboard`, WATCH auf `grafana_dashboard=1`, alle Namespaces, Ausgabe nach `/tmp/dashboards` |
| Bestehender File-Provider | `sidecarProvider`, Root-Verzeichnis ohne zusätzlichen Ordner, Intervall 30 s, `allowUiUpdates=false` |
| Ansicht | Dashboard-Version 2, Classic-JSON-Modell mit Schema 39; 30 Panels einschließlich vier Abschnittszeilen und Einleitung |
| Zeit und Aktualisierung | Standard letzte Stunde, Browser-Zeitzone, Refresh 30 s; Zeitbereich über Grafanas Time Picker wählbar |

Vor der Erstbereitstellung fand die Live-Prüfung Grafana **13.3.2**, eine
gesunde Datenbank und 24 bestehende Dashboards; die neue UID war unbesetzt.
Nach der Bereitstellung sind 25 Dashboards vorhanden. Die Sidecar-/Provider-Einstellungen und
die Datasource wurden gegen laufende Ressourcen und das vorhandene Chart
`kube-prometheus-stack` 94.1.0 geprüft. Der Sidecar kann die neue ConfigMap mit
seinen bestehenden Berechtigungen übernehmen. Das Helm-Release, dessen Werte,
die bestehenden Dashboards und alle Workloads bleiben unverändert. Terraform
lädt die separate JSON-Datei mit `file()`; eine Precondition schützt die stabile
UID. Dateiname und UID nicht wechseln, um doppelte Dashboards zu vermeiden.

Die Verwendung des Classic-Modells und stabiler UIDs folgt der
[Grafana-JSON-Dokumentation](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/)
und der vorhandenen
[Datei-Provisionierung](https://grafana.com/docs/grafana/latest/administration/provisioning/#dashboards).
Änderungen werden im Repository gepflegt; die Oberfläche ist nicht die
maßgebliche Konfigurationsquelle. Dieses Dashboard ergänzt das bestehende
Monitoring, ohne neue Alert-Regeln oder Komponenten einzurichten.

### Inhalte und Bedeutung der Messwerte

| Abschnitt | Inhalt und Metrikquellen |
|---|---|
| Überblick | Host-GPU-Auslastung und VRAM, Node-CPU/-RAM, bereite AI-Container, Anzahl UP / gesamter entdeckter Prometheus-Targets |
| Host GPU | `nvidia_smi_*` für Auslastung, belegten/gesamten VRAM, GPU-Temperatur, Board-Leistung und SM-/Speichertakt als Zeitreihen |
| Kubernetes Node | `node_cpu_seconds_total`, `node_memory_MemAvailable_bytes` und `node_memory_MemTotal_bytes` |
| AI Workloads | cAdvisor-CPU-Rate und Memory Working Set für Container `ollama` und `open-webui` in Namespace `ai`; Modell-Pull-Jobs ausgeschlossen |
| Requests / Limits | CPU- und RAM-Verbrauch geteilt durch positive `kube_pod_container_resource_requests` bzw. `kube_pod_container_resource_limits`; Join auf Namespace, Pod und Container |
| Pod-Zustand | Aktive Phase, Container-Readiness und kumulative Neustarts je Pod-Lebensdauer aus kube-state-metrics |
| Monitoring | `up`, `nvidia_smi_last_collect_success`, Alter des letzten Sammlungserfolgs und `nvidia_smi_nvml_return_code`; Statushistorie aller entdeckten Targets |

GPU-Werte beschreiben ausdrücklich die **physische Host-GPU einschließlich
Desktop-Anwendungen**, nicht nur Ollama. Node Exporter sieht im kind-Node den
gemeinsamen Host-Kernel; dessen CPU-/RAM-Sicht ist keine isolierte VM-Messung
und kein AI-Namespace-Verbrauch. Anwendungsmetriken werden davon getrennt
angezeigt. Anwendungs-CPU wird in mCPU (1.000 mCPU = ein Kern), Node-CPU und
Quoten werden in Prozent dargestellt. Speicher wird in IEC-Bytes,
GPU-Temperatur in °C, Leistung in Watt und Takte aus Hertz automatisch in
MHz/GHz formatiert. Node-RAM-Nutzung ist `MemTotal - MemAvailable`, der
Containerwert ist Working Set und nicht Prozess-RSS.

100 % in einem Quotenpanel entspricht dem konfigurierten Request oder Limit.
Ein Request darf überschritten werden; die Diagramme begrenzen diese Werte
nicht auf 100 %. Fehlende oder nullwertige Quoten ergeben keine Quote. Die
CPU-Abfragen verwenden Grafanas `$__rate_interval` statt eines vom gewählten
Zeitbereich unabhängigen Zählerdifferenz-Tricks.

Ein erfolgreicher HTTP-Scrape allein beweist keine NVML-Sammlung. GPU-
Messpanels verlangen zusätzlich `up=1`, Sammlungserfolg 1 und ein Erfolgsalter
unter 60 s. Bei Nichterfüllung entstehen Lücken. Monitoring-Panels zeigen die
Rohzustände weiterhin, damit der Fehler sichtbar bleibt. `No data` bleibt von
einem tatsächlichen Messwert 0 unterscheidbar; kein `or vector(0)`, kein
Verbinden von Datenlücken und keine Aufnahme nicht unterstützter GPU-Felder.
Die Target-Übersicht beschreibt entdeckte Ziele; aus der Konfiguration entfernte
Ziele werden nicht künstlich wiederhergestellt.

### Validierung und vollständige Pläne

Der wiederholbare, ausschließlich lesende Check benötigt nur Python 3:

```sh
# JSON-Struktur, eindeutige Schlüssel/IDs, Panel-Raster und Datasource-Verweise
python3 dashboards/validate.py

# In einem separaten Terminal nur lokalen Prometheus-Port-Forward starten:
kubectl --kubeconfig=cluster/kubeconfig -n monitoring port-forward --address=127.0.0.1 svc/monitoring-kube-prometheus-prometheus 19090:9090

# Bestehende Prometheus-API prüfen, ohne Grafana-Import oder Infrastrukturänderung:
python3 dashboards/validate.py --prometheus-url http://127.0.0.1:19090
# Den temporären Port-Forward anschließend mit Strg+C beenden.
```

Ergebnis am 01.12.2026: **28 unterschiedliche Instant-Abfragen und 19 historische
Abfragen** über je 15 Minuten mit 30-s-Schritten lieferten Daten ohne
nichtendliche Werte oder API-Abfragewarnungen. `$__rate_interval` wurde für
diesen Test durch 2 Minuten ersetzt, entsprechend vier 30-s-Scrape-Intervallen.
Weitere **17 Negativprüfungen** mit nicht vorhandenem AI-Namespace bzw.
absichtlich unerfülltem GPU-Frischefilter lieferten leere Ergebnisse statt
erfundener Nullwerte. Alle 31 Panel-Targets sind durch diese Abfragen abgedeckt.
Die Prüfung ersetzt keine Grafana-Rendering- oder Browser-Abnahme.

Die vollständigen Ausgangspläne waren ohne geplante Änderungen. Ein erster
apps-Plan scheiterte beim Abruf des unveränderten Charts mit HTTP 618; der
erneute vollständige Abruf gelang ohne Konfigurationsänderung. Die ursprünglichen
vollständigen Vorschaupläne vor der Erstbereitstellung ergaben bei erfolgreichem
`fmt -check` / `validate`:

| Root | Neu | Geändert | Gelöscht | Plan-Exitcode |
|---|---:|---:|---:|---:|
| `cluster/` | 0 | 0 | 0 | 0 |
| `apps/` | 1 | 0 | 0 | 2 |
| `ai/` | 0 | 0 | 0 | 0 |

Die damals einzige geplante Neuanlage war die Dashboard-ConfigMap. Bekannte Refresh-
Normalisierungen leerer Provider-Felder in `cluster/` und `ai/` verursachen
keine geplanten Änderungen. Bestehende Ressourcen und die 24 Dashboard-
ConfigMaps bleiben erhalten; alle 13 Prometheus-Targets sind UP.

### Bereitstellung und technische Abnahme von Version 2

Die erste, separat genehmigte Bereitstellung ergänzte genau eine ConfigMap:
`1 added, 0 changed, 0 destroyed`. Der Betreiber nahm anschließend die technische
Funktion ab. Die danach ausschließlich an der Darstellung vorgenommenen
Änderungen wurden in Commit `c4a4e5b` geprüft und erneut separat freigegeben.
Alle 31 Panel-Targets einschließlich PromQL und Datasource-Verweisen sowie die
Einheiten blieben unverändert. Die Darstellung verwendet kurze Titel und
Legenden, größere Stat-Karten mit einheitlichen 48-px-Werten, ausreichend Platz
für Pod-Namen und lesbare Timeline-Zustände.

Die frischen vollständigen Pläne unmittelbar vor dem zweiten Apply enthielten:

| Root | Neu | In-place geändert | Gelöscht | Plan-Exitcode |
|---|---:|---:|---:|---:|
| `cluster/` | 0 | 0 | 0 | 0 |
| `apps/` | 0 | 1 | 0 | 2 |
| `ai/` | 0 | 0 | 0 | 0 |

Die einzige Änderung war der JSON-Inhalt von
`kubernetes_config_map_v1.grafana_ai_dashboard`. Der gespeicherte vollständige
apps-Plan wurde ohne Targeting angewendet: **0 added, 1 changed, 0 destroyed**.
Es gab keine zusätzliche Design-, Query-, Helm- oder Infrastrukturänderung.

| Prüfung am 01.12.2026 | Ergebnis |
|---|---|
| Automatische Übernahme | Der vorhandene Sidecar schrieb die Datei um **17:53:19 CET** und erhielt HTTP 200 für den automatischen Provider-Reload; kein manueller Import oder Neustart. |
| Version und Identität | Grafana meldet Version **2**, UID `ai-infrastructure`, `provisioned=true` und `provisionedExternalId=ai-infrastructure.json`; ConfigMap-UID unverändert. |
| Definition | Alle 30 Paneldefinitionen einschließlich Raster, Titel, Datenquelle, Queries, Einheiten und Darstellungsoptionen stimmen mit `c4a4e5b` überein. |
| Tatsächlicher Browser | 26 Inhalts-Panels und vier Abschnittszeilen gerendert; keine JavaScript-Ausnahmen oder HTTP-Fehler. Geprüft wurde die echte provisionierte Version ohne Browser-Response-Ersetzung. |
| Darstellung | Große, einheitliche Stat-Werte, kurze Titel und Legenden, vollständig sichtbare Pod-Namen; grüne Zustände zeigen `UP` bzw. `Ready` statt `1+`. |
| Statusfarben | Aktuell gesunde Zustände sind grün; die Textzuordnungen für `DOWN` / `Not ready` sind rot, fehlende Zustände grau. Produktionsfehler wurden hierfür nicht absichtlich ausgelöst. |
| Live-Abfragen | Über die tatsächliche Grafana-Datenquelle UID `prometheus` liefern alle 28 unterschiedlichen Instant-Abfragen und 19 historischen Abfragen endliche Daten ohne Abfragewarnungen. |
| Historie und Einheiten | Zeitreihen über 15 Minuten mit 30-s-Schritten geprüft; Darstellung in Prozent, IEC-Bytes, mCPU, °C, Watt und MHz/GHz korrekt; standardmäßig letzte Stunde und 30-s-Refresh. |
| Dashboards | Genau **25** vorhanden; UIDs, Titel und Inhaltsprüfsummen der 24 übrigen Dashboards unverändert. |
| Monitoring | **13/13** aktive Prometheus-Targets UP und ohne Scrape-Fehler. |
| Bestandsschutz | Die 50 verglichenen Ressourcen-Spezifikationen/UIDs und 31 Pods samt Neustartzählern sind unverändert; insbesondere kein Anwendungs- oder Grafana-Neustart. |

Die technische Abschlussprüfung erfolgte um **17:54:28 CET**. Vollständige
Folgepläne sowie `fmt -check` und `validate` sind erfolgreich:

| Root | Neu | Geändert | Gelöscht | Plan-Exitcode |
|---|---:|---:|---:|---:|
| `cluster/` | 0 | 0 | 0 | 0 |
| `apps/` | 0 | 0 | 0 | 0 |
| `ai/` | 0 | 0 | 0 | 0 |

Bekannte Refresh-Normalisierungen leerer Provider-Felder in `cluster/` und
`ai/` erzeugen keine geplanten Infrastrukturänderungen. Die geprüfte
Dashboard-JSON wurde nach dem Apply nicht weiter verändert. Dieser Stand ist
technisch geprüft. Die anschließend erfolgreich abgeschlossene persönliche
Abnahme ist im folgenden Abschnitt dokumentiert; ein Merge ist noch nicht
erfolgt.

### Persönliche visuelle Abnahme am 01.12.2026

Der Betreiber hat die persönliche visuelle Abnahme des **Grafana AI
Infrastructure Dashboards Version 2** ausdrücklich als erfolgreich abgeschlossen
bestätigt. Damit sind die dokumentierte technische Prüfung und die persönliche
visuelle Abnahme erfolgt; der Meilenstein ist abgeschlossen. Beide bestehenden
Roadmaps kennzeichnen die Bereitstellung und persönliche Abnahme als erledigt.

Dieser Abschluss aktualisiert ausschließlich Dokumentation, Roadmaps und den
Status von PR #19. Die Dashboard-JSON, Queries, Datenquellen und bestehende
Infrastruktur bleiben unverändert. PR #19 wird nach Git-, CI- und
Merge-Fähigkeitsprüfung auf **Ready for Review** gesetzt. Ein Merge ist für
diesen Schritt ausdrücklich nicht freigegeben; es erfolgt kein erneuter Apply.

### Lokaler Zugriff und persönliche Abnahme

Der lokale Zugriff verwendet weiterhin ausschließlich Port-Forwarding:

```sh
kubectl --kubeconfig=cluster/kubeconfig -n monitoring port-forward --address=127.0.0.1 svc/monitoring-grafana 3000:80
```

Mit dem bestehenden Grafana-Konto unter
`http://127.0.0.1:3000/d/ai-infrastructure/ai-infrastructure` anmelden. Es wurden
keine neuen Konten oder Zugangsdaten angelegt; Zugangsdaten nicht in Chat,
Repository oder Prüfprotokolle übernehmen.

Für die persönliche Abnahme Layout, Beschriftungen, Einheiten, Statusfarben,
Zeitbereich und historische Daten prüfen. Nicht in den gewählten Zeitraum
fallende Messhistorie muss leer bleiben dürfen. Die technische Prüfung ersetzt
nicht die persönliche Abnahme. Für spätere Änderungen an der JSON-Datei erneut
einen vollständigen Plan prüfen; eine Aktualisierung der bestehenden ConfigMap
benötigt eine eigene Apply-Freigabe.

Es gibt keinen neuen öffentlichen Zugang und keine Änderung an GPU Exporter,
Ollama, Open WebUI oder deren GPU-/Netzwerkkonfiguration. Die bestehende
24-Stunden-Retention und der temporäre Prometheus-/Grafana-Speicher bleiben
unverändert; insbesondere existiert keine GPU-Historie vor dem ersten Scrape.

## Kubernetes MCP in VS Code

Codex startet [`containers/kubernetes-mcp-server` 0.1.3](https://github.com/containers/kubernetes-mcp-server/releases/tag/v0.1.3)
aus `.codex/config.toml` lokal mit `npx` über stdio. Die Server-Konfiguration
`.codex/kubernetes-mcp.toml` bietet vier lesende Werkzeuge an und sperrt
Secrets. Ein geerbter Terraform-MCP-Server ist für dieses Projekt deaktiviert.

Terraform verwaltet den ServiceAccount `web/codex-mcp`, eine gemeinsame ClusterRole
und je ein RoleBinding in `web` und `monitoring`. Die Bindings begrenzen
`get` und `list` für Pods, Services, Events, Deployments, DaemonSets,
StatefulSets und Ingresses auf diese zwei Namespaces. Secrets, Pod-Exec,
Pod-Logs und Änderungen an Workloads sind nicht erlaubt.

Am 27.11.2026 erstellte der geprüfte Plan genau diese vier RBAC-Ressourcen.
`kubectl auth can-i` bestätigte mit dem ServiceAccount 28 erlaubte und 55
verbotene Abfragen. Echte MCP-Aufrufe lasen Pods, Deployments und Services in
`web` und `monitoring`. Secrets und die übrigen fünf Namespaces wurden
abgewiesen. Eine generische Pod-Liste ohne Namespace verwendet `web` aus dem
kubeconfig-Kontext. Der Codex-App-Server konnte die Pods in `web` über MCP lesen.
Die Folgepläne für `apps/` und `cluster/` meldeten keine Änderungen.

Nach der Tunnel-Bereitstellung las Codex über MCP in `web` vier Pods, drei
Deployments, zwei Services und einen Ingress. Eine Secret-Liste wurde
abgewiesen.

Bei der Abschlussprüfung nach PR #10 am 27.11.2026 war der kurzlebige Token
abgelaufen. Er wurde für denselben ServiceAccount mit einer Stunde Laufzeit
erneuert; die lokale kubeconfig blieb im Modus `0600` und von Git ausgeschlossen.
Anschließend lasen echte MCP-Tool-Aufrufe erfolgreich Pods, Deployments und
Services in `web` und `monitoring`. Secret-Abfragen und Pods in `kube-system`
wurden abgewiesen. `kubectl auth can-i` mit der MCP-kubeconfig bestätigte
zusätzlich die Sperren für Secrets, Pod-Exec, Erstellen, Ändern und Löschen
sowie Zugriffe auf `cert-manager`. Die RBAC-Konfiguration blieb unverändert.

Eine separate kubeconfig mit kurzlebigem Token liegt lokal vor. Bei Ablauf
vom Projektverzeichnis aus mit `jq` und dem kubectl aus dem Projektcache
erneuern. Die Admin-kubeconfig wird nur für diesen manuellen Schritt verwendet.
Der MCP-Prozess erhält ausschließlich `cluster/kubeconfig.mcp`.

```sh
(
  set -euo pipefail
  umask 077
  kubectl_lab="${XDG_CACHE_HOME:-$HOME/.cache}/kubernetes-ai-iac/kubectl/v1.35.8/kubectl"
  lab_admin() {
    "$kubectl_lab" --kubeconfig=cluster/kubeconfig --context=kind-kubernetes-ai-iac "$@"
  }
  connection=$(lab_admin config view --minify --flatten -o 'jsonpath-as-json={.clusters[0].cluster}' |
    jq -ce '.[0] | {server, "certificate-authority-data"} | select(.server and ."certificate-authority-data")')
  mcp_tmp=$(mktemp cluster/kubeconfig.mcp.XXXXXX)
  trap 'rm -- "$mcp_tmp"' EXIT
  lab_admin -n web create token codex-mcp --duration=1h |
    jq -Rce --argjson connection "$connection" 'select(length > 0) | {
      apiVersion: "v1", kind: "Config", "current-context": "codex-mcp",
      clusters: [{name: "kind-lab", cluster: $connection}],
      contexts: [{name: "codex-mcp", context: {cluster: "kind-lab", user: "codex-mcp", namespace: "web"}}],
      users: [{name: "codex-mcp", user: {token: .}}]
    }' > "$mcp_tmp"
  mv -- "$mcp_tmp" cluster/kubeconfig.mcp
  trap - EXIT
)
```

Die Datei hat Modus `0600` und wird von Git ignoriert. Das Token gilt eine
Stunde. In VS Code das Projektverzeichnis als vertrauenswürdigen Workspace
öffnen und die Codex-Erweiterung neu starten. `codex mcp list` zeigt im
Projektverzeichnis den lokalen Server `kubernetes` als aktiviert an.

Beispielabfragen im Codex-Chat:

- „Liste über Kubernetes MCP die Pods, Deployments und Services in `web` und
  `monitoring`. Nutze keine Shell.“
- „Prüfe ausschließlich über Kubernetes MCP, ob eine Pod-Liste in `kube-system`
  und eine Secret-Liste in `monitoring` abgewiesen werden. Gib nur das Ergebnis aus.“

## Portfolio documentation and screenshot review

[Back to the English portfolio overview](../README.md).

The original technical README above is retained in German, including the local
verification updates made after PR #10. Run all commands from the repository
root; paths in command examples are relative to that directory.

Before publication, all six supplied screenshots were inspected visually and
checked for embedded PNG text and EXIF metadata: `grafana-cluster.png`,
`grafana-node.png`, `grafana-workloads.png`, `cloudflare.png`, `website.png` and
`kubernetes-mcp.png`. No API tokens, passwords, private keys, account IDs or
session credentials were found. The Node Exporter view includes a private
Docker network address; other visible identifiers are lab resource names and
the public project domain. Image metadata contains only DPI information. The
screenshots are retained unchanged and represent captured lab observations,
not performance benchmarks or availability guarantees.

## Ollama und optionale NVIDIA-GPU-Integration

Stand 28.11.2026: Die freigegebene GPU-Integration ist angewendet und getestet.
Kubernetes meldet eine NVIDIA-GPU; ein regulärer CUDA-Test-Pod hat erfolgreich
einen Kernel ausgeführt und wurde danach entfernt. Ollama läuft im Namespace
`ai` auf der GPU, alle drei bestehenden Modelle funktionieren weiterhin.
Der bestehende Cluster, PVC und Modellbestand wurden erhalten. Die anfängliche
NVML-Suchpfadkorrektur ist unten mit Ursache und Ergebnis dokumentiert.

### Bestand und Architektur

`ai/main.tf` verwaltet Namespace, Ollama-Deployment, privaten ClusterIP-Service,
einen 10-Gi-PVC und drei abgeschlossene Model-Pull-Jobs. `prevent_destroy` schützt
den PVC. Die Strategie `Recreate` vermeidet zwei gleichzeitig laufende Ollama-
Replikas mit demselben Datenträger beziehungsweise derselben einzelnen GPU.
Ein GPU-Wechsel startet ausschließlich Ollama neu und unterbricht seine API kurz.
Die alten YAML-Dateien in `labs/ollama/` dokumentieren den ursprünglichen CPU-Lab;
sie nicht parallel zur Terraform-Konfiguration erneut anwenden.

```text
Host: RTX 3060, NVIDIA-Treiber + Container Toolkit
  └─ kind-Node: CUDA/NVML-Bibliotheken + nvidia-cdi-hook
       ├─ NVIDIA Device Plugin → CDI-Spezifikation → containerd / runc
       └─ Kubernetes nvidia.com/gpu: 1 → Ollama in ai → bestehender Modell-PVC
```

Der Device Plugin schreibt seine CDI-Spezifikation in `/var/run/cdi` des Nodes
und meldet die GPU an kubelet. `cdi-cri` übergibt die konkrete Geräteauswahl über
die CRI-Schnittstelle an containerd. Dafür ist kein zusätzlicher NVIDIA-
RuntimeClass-Handler nötig. Die vorhandene containerd-Konfiguration aktiviert
CDI bereits. Treiber, Docker, containerd und Cluster müssen nach aktuellem Befund
nicht neu gestartet oder neu erstellt werden.

| Komponente | Festgelegter Stand |
|---|---|
| GPU / Host-Treiber | RTX 3060, 12 GiB VRAM / 580.178.04 |
| NVIDIA Container Toolkit | 1.20.2, bereits auf dem Host installiert |
| Kubernetes / containerd | 1.35.8 / 2.3.4 |
| Terraform / Provider | 1.17.2 / Kubernetes 3.5.0 und Helm 3.3.0 |
| NVIDIA Device Plugin | Offizielles Helm-Chart 0.19.2, Image v0.19.2 mit amd64-Digest im Code |
| CUDA-Test | NVIDIA VectorAdd für CUDA 12.5.0, amd64-Digest im Manifest |
| Ollama | API-Version 0.40.19; vorhandenes, unverändertes Image per Digest in `ai/main.tf` |

Das NVIDIA-Chart erlaubt Kubernetes ab 1.10; Plugin 0.19.2 verwendet Kubernetes-
Bibliotheken 0.35.5 und passt damit zur vorhandenen 1.35-Version. GFD und NFD
sind deaktiviert. Ein fester Node-Selector ersetzt die sonst vom Chart erwarteten
GPU-Erkennungslabels. `affinity: null` entfernt die voreingestellte Affinität;
ein leeres Objekt würde die Helm-Vorgaben nicht zuverlässig entfernen.
Das offizielle Chart legt außerdem ein MPS-Control-DaemonSet an. Mangels
`nvidia.com/mps.capable=true` bleibt dieses ohne Pod. MPS und GPU-Sharing werden
nicht aktiviert.

Quellen: [Device Plugin 0.19.2](https://github.com/NVIDIA/k8s-device-plugin/tree/v0.19.2),
[Chart-Werte](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/deployments/helm/nvidia-device-plugin/values.yaml),
[CDI im Toolkit 1.20.2](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/1.20.2/cdi-support.html),
[Kubernetes Device Plugins](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/),
[Ollama GPU-Unterstützung](https://docs.ollama.com/gpu).

### Reproduzierbare Vorbereitung des vorhandenen Nodes

`ai/prepare-kind-gpu.py` benötigt nur Python-Standardbibliothek, Docker und die
bereits installierten NVIDIA-Werkzeuge. Es prüft Clustername, Treiber- und
Toolkit-Version, vorhandene NVIDIA-Gerätedateien und aktives CDI. NVIDIA liefert
das Dateiinventar; daraus werden ausschließlich CUDA-/NVML-Bibliotheken,
`nvidia-smi` und `nvidia-cdi-hook` übernommen. Die Vorschau wählt hier neun Dateien
mit zusammen etwa 317 MiB. Sie kopiert keine Grafikbibliotheken, Sockets,
Kubeconfigs oder Modellinhalte.

```sh
# Nur Diagnose/Vorschau, keine Node-Änderung:
python3 ai/prepare-kind-gpu.py
terraform -chdir=ai init -input=false -lockfile=readonly
terraform -chdir=ai fmt -check
terraform -chdir=ai validate
terraform -chdir=ai plan -input=false
```

Erst nach Freigabe kopiert `python3 ai/prepare-kind-gpu.py --apply` die Dateien
nach `/usr/lib/x86_64-linux-gnu`, `/usr/local/bin` beziehungsweise den CDI-Hook nach
`/usr/bin` im **vorhandenen kind-Node** und führt dort `ldconfig` aus. Der Host-
Treiber wird nicht geändert. Danach erzeugt der offizielle Device Plugin die
zu diesem Node passende CDI-Spezifikation. Das Skript hält diese Vorbereitung
bewusst außerhalb von `cluster/main.tf`, damit kein Cluster-Ersatz ausgelöst wird.

Die Docker-Gruppe erlaubt weitreichende Node-Zugriffe; das Skript nur aus einem
geprüften Checkout ausführen. Der Device Plugin benötigt privilegierten Zugriff
auf den GPU-Node und dessen Treiber-Dateisystem. **Ollama und der CUDA-Test-Pod
werden nicht privilegiert betrieben.** Ihre GPU-Zuweisung erfolgt regulär über
`nvidia.com/gpu: 1`; Ollamas API bleibt ohne öffentlichen Ingress.

### Gestufte Aktivierung nach Freigabe

Eine einzige GPU kann nicht gleichzeitig exklusiv an Ollama und den Test-Pod
vergeben werden. Deshalb zuerst den Device Plugin installieren, den separaten
Test abschließen und erst danach Ollama auf GPU umstellen. Alle Befehle laufen
vom Repository-Verzeichnis aus. State, Backups und gespeicherte Pläne bleiben
lokal, von Git ausgeschlossen und im Modus `0600`.

```sh
set +x
umask 077
kubectl_lab="${XDG_CACHE_HOME:-$HOME/.cache}/kubernetes-ai-iac/kubectl/v1.35.8/kubectl"
gpu_plan_dir=$(mktemp -d "${TMPDIR:-/tmp}/kubernetes-ai-gpu-plan.XXXXXXXX")

# Neuer Checkout: VOR dem ersten GPU-Plan dauerhaft aktivieren.
# Nur anlegen, wenn noch keine lokale GPU-Konfiguration vorhanden ist.
if [ ! -e ai/gpu.auto.tfvars ]; then
  printf 'enable_gpu = true\n' > ai/gpu.auto.tfvars
fi
chmod 600 ai/gpu.auto.tfvars
# Bei vorhandener Datei sicherstellen, dass enable_gpu = true gesetzt ist.

# Nach Freigabe: Node vorbereiten, dann nur den Plugin-Bootstrap planen.
python3 ai/prepare-kind-gpu.py --apply
terraform -chdir=ai plan -input=false -target=helm_release.nvidia_device_plugin -out="$gpu_plan_dir/plugin.tfplan"
# Erwartet: 1 to add, 0 to change, 0 to destroy. Vor Apply prüfen.
terraform -chdir=ai apply "$gpu_plan_dir/plugin.tfplan"

"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n kube-system rollout status daemonset/nvidia-device-plugin --timeout=180s
"$kubectl_lab" --kubeconfig=cluster/kubeconfig get node kubernetes-ai-iac-control-plane -o 'jsonpath={.status.capacity.nvidia\.com/gpu}{" / "}{.status.allocatable.nvidia\.com/gpu}{"\n"}'

# Erst nach bestätigter GPU-Ressource: regulärer CUDA-Test-Pod.
"$kubectl_lab" --kubeconfig=cluster/kubeconfig apply -f labs/ollama/gpu-test-pod.yaml
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n ai wait --for=jsonpath='{.status.phase}'=Succeeded pod/gpu-test --timeout=180s
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n ai logs gpu-test
# Erwartet: Test PASSED. Danach ausschließlich diesen Test-Pod entfernen.
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n ai delete pod gpu-test

# Frischer vollständiger Plan nach dem Plugin-Bootstrap:
terraform -chdir=ai plan -input=false -out="$gpu_plan_dir/ollama-gpu.tfplan"
# Erwartet: 0 to add, 1 to change, 0 to destroy; nur Ollama aktualisieren.
terraform -chdir=ai apply "$gpu_plan_dir/ollama-gpu.tfplan"
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n ai rollout status deployment/ollama --timeout=180s
terraform -chdir=ai plan -input=false -detailed-exitcode
```

`-target` ist hier eine einmalige Bootstrap-Ausnahme für die Hardwareprüfung;
danach immer einen vollständigen Plan verwenden. Die vorab gespeicherte
GPU-Vorschau darf nach dem ersten Apply nicht wiederverwendet werden: Der State
hat sich geändert. Der gewünschte GPU-Betrieb ist inzwischen dauerhaft in der
lokalen Datei `ai/gpu.auto.tfvars` hinterlegt:

```hcl
enable_gpu = true
```

Terraform lädt sie bei normalen Befehlen mit `-chdir=ai` automatisch. Die Datei
hat Modus `0600`, ist durch `*.tfvars` von Git ausgeschlossen und enthält keine
Zugangsdaten. Auf einem neuen Checkout bleibt der Standard CPU; die lokale
GPU-Einstellung muss deshalb wie oben gezeigt **vor dem ersten GPU-Terraform-Plan**
angelegt beziehungsweise auf `true` gesetzt werden. Andernfalls plant Terraform
den optionalen Plugin-Release nicht. Auch ein Rückwechsel auf CPU
erfordert einen geprüften Plan und eine Freigabe. Der abschließende vollständige
AI-Plan hat die lokale Einstellung ohne CLI-Variablen geladen und keine
Änderungen gemeldet.

### Behobener Startfehler: NVML-Suchpfad

Der erste freigegebene Bootstrap hat neun Treiber-/Hook-Dateien in den Node
kopiert und `ldconfig` ausgeführt. `nvidia-smi` funktioniert weiterhin im Node.
Der gezielte Terraform-Apply meldete exakt `1 added, 0 changed, 0 destroyed`.
Die erfolgreiche Anlage des Helm-Releases war jedoch kein Nachweis für einen
funktionsfähigen Device Plugin: Sein Container beendet sich mit
`CDI --device-list-strategy options are only supported on NVML-based systems`
und startet im Backoff erneut.

Ursache im ursprünglichen Bootstrap: Die Treiberbibliotheken wurden unter
`/usr/local/lib` abgelegt. Die NVML-Suche des Plugins berücksichtigt beim
eingebundenen Driver-Root nur vordefinierte Systembibliotheksverzeichnisse,
darunter `/usr/lib/x86_64-linux-gnu`, nicht `/usr/local/lib`.
Siehe [NVIDIAs NVML-Pfadauflösung](https://github.com/NVIDIA/go-nvlib/blob/v0.10.0/pkg/nvlib/info/root.go).
Die Ein-Zeilen-Korrektur im Skript verwendet deshalb das Systemverzeichnis.
Nach zusätzlicher Freigabe wurden dieselben Bibliotheken dort bereitgestellt
und `ldconfig` ausgeführt. Der nächste automatische Container-Start war
erfolgreich. Für die Plugin-Reparatur war kein expliziter Pod-, Docker-,
containerd- oder Cluster-Neustart erforderlich. Die acht Neustarts des Plugin-Containers stammen aus
der anfänglichen Fehlersuche; nach der Korrektur blieb er stabil und bereit.

Der Plugin hat `/var/run/cdi/k8s.device-plugin.nvidia.com-gpu.json` mit CDI-Schema
0.7.0 und genau einem Gerät erzeugt. kubelet meldet `nvidia.com/gpu: 1` als
Capacity und Allocatable. Der freigegebene vollständige AI-Apply änderte danach
ausschließlich das Ollama-Deployment (`0 added, 1 changed, 0 destroyed`).
Die erwartete Ollama-Pod-Erneuerung dauerte beim Apply etwa 16 Sekunden.

Der CDI-Generator protokolliert Hinweise auf nicht vorhandene optionale
Grafik-/Vulkan-Dateien sowie leere GDRCopy-/GDS-Spezifikationen. Diese Funktionen
werden nicht installiert oder verwendet. CUDA-Test und Ollama-Inferenz sind
unabhängig davon erfolgreich; die GPU-Spezifikation selbst ist gültig.

### Verifizierte Ergebnisse nach Aktivierung

| Prüfung am 28.11.2026 | Ergebnis |
|---|---|
| Host und kind-Node | `nvidia-smi` erkennt RTX 3060 und Treiber 580.178.04 |
| containerd | 2.3.4, CDI aktiv, Suchpfade `/etc/cdi` und `/var/run/cdi` |
| Aktueller Kubernetes-Stand | Eine GPU, Node `Ready`, keine Node-Pressure; alle 23 laufenden Pods bereit, drei Model-Pull-Pods abgeschlossen |
| Modelle / Datenträger | Alle drei Modelle verfügbar; PVC `Bound`; alle drei Pull-Jobs erfolgreich |
| Terraform init / fmt / validate | Erfolgreich; Helm 3.3.0 in der AI-Lockdatei ergänzt |
| CPU-Plan vor Aktivierung | Keine Änderungen |
| Plugin-Bootstrap-Apply | Genau ein Helm-Release angelegt; Plugin nach Pfadkorrektur bereit |
| Vollständige GPU-Vorschau | Genau ein Helm-Release neu und Ollama aktualisiert; keine Löschungen |
| Ollama-GPU-Apply | Nur das bestehende Deployment aktualisiert; keine weiteren Änderungen oder Löschungen |
| Abschließender AI-Plan | Exitcode 0, keine Änderungen; lokale GPU-Einstellung automatisch geladen |
| Cluster-Plan | Keine Änderungen, kein Neuaufbau |
| Plattform-Konfiguration `apps/` | Validierung erfolgreich; vollständiger Plan mangels separater Cloudflare-Umgebungsvariablen hier nicht ausführbar |
| Helm-Rendering / Node-Bootstrap | Erfolgreich; neun Treiber-/Hook-Dateien im bestehenden Node bereitgestellt |
| Bestehende Plattform | Öffentliche Webseite HTTP/2 200 mit gültigem TLS; Grafana HTTP 200 und Datenbank `ok`; 12/12 Prometheus-Ziele `up` |
| CUDA-Test-Pod | Unprivilegiert, genau eine GPU; VectorAdd für 50.000 Elemente meldet `Test PASSED`, Exitcode 0; Pod anschließend entfernt |
| Ollama-GPU-Inferenz | Alle drei Modelle erfolgreich; GPU-Speicherbelegung über `/api/ps` bestätigt |
| Bestandsschutz | Modell-Digests, PVC-/PV- und Node-Identitäten unverändert; bestehende Plattform-Pods ohne zusätzliche Neustarts |

**Prüfgrenze der GPU-Abnahme am 28.11.2026:** Der vollständige `apps/`-Driftcheck
war damals mangels Cloudflare-Variablen noch offen. Er wurde am 29.11.2026
nachgeholt; nach den genehmigten HTTPS-Phasen meldet der vollständige Plan
keine Änderungen. Details stehen unter [HTTPS-Abnahme](#durchgeführte-staging--und-production-abnahme).

Erste CPU-Referenz während der Vorbereitung: `qwen2.5:1.5b`, Digest
`65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`,
Q4_K_M, identisches Ollama-Image, vier CPU-Threads, Kontext 2048, Seed 42,
Temperatur 0, 128 Ausgabetokens, ein Warm-up und drei Messungen. Prompt:
`Write a detailed numbered list of twenty practical Kubernetes maintenance tasks. Explain every task in two full sentences.`

| CPU-Lauf | Generierte Tokens/s |
|---|---:|
| 1 | 26.20 |
| 2 | 26.41 |
| 3 | 26.42 |
| Median | 26.41 |

Berechnung aus Ollamas API: `eval_count / eval_duration * 1e9`. Modell-Ladezeit
und Prompt-Auswertung sind darin nicht enthalten. `/api/ps` bestätigte beim
CPU-Lauf `size_vram = 0`. Die folgende aktuelle Vergleichsmessung wurde während
der Aktivierung mit einer frischen CPU-Referenz und denselben Bedingungen für
die GPU durchgeführt. Für den Nachweis wurden zusätzlich `/api/ps`, `ollama ps`,
die Ollama-Logs und GPU-Speicher/Prozesse über `nvidia-smi` geprüft. Ein sichtbares
Gerät oder eine schnelle Antwort allein beweist keine GPU-Inferenz. Die API
wurde dafür ausschließlich lokal weitergeleitet:

```sh
"$kubectl_lab" --kubeconfig=cluster/kubeconfig -n ai port-forward --address=127.0.0.1 svc/ollama 11434:11434
```

Im zweiten Terminal `http://127.0.0.1:11434/api/tags`, `/api/ps` und
`/api/generate` verwenden. Der konkrete Benchmark-Request ist:

```json
{"model":"qwen2.5:1.5b","prompt":"Write a detailed numbered list of twenty practical Kubernetes maintenance tasks. Explain every task in two full sentences.","stream":false,"keep_alive":"5m","options":{"temperature":0,"seed":42,"num_ctx":2048,"num_predict":128,"num_thread":4}}
```

Referenz: [Ollama Generate API](https://docs.ollama.com/api/generate).
`qwen2.5:0.5b` und `smollm2:135m` dürfen beim Test nicht gelöscht oder erneut
gezogen werden. Modellbestand und Digests vor und nach dem GPU-Wechsel
vergleichen. Der Host nutzt die GPU auch für die grafische Oberfläche;
Hintergrundlast kann Benchmarks beeinflussen. Kein Leistungsversprechen aus
einzelnen Lab-Messungen ableiten.

### CPU-/GPU-Vergleich während der Aktivierung

Beide Reihen verwenden exakt den obigen JSON-Request, dieselbe Ollama-Version
0.40.19, dasselbe Image, denselben Modell-Digest, vier CPU-Threads, Kontext 2048,
Seed 42, Temperatur 0 und dieselben Limits von vier CPUs und 4 GiB RAM. Nach je
einem Warm-up folgen drei Messungen mit jeweils 128 generierten Tokens.
Begleitend wird in beiden Reihen mit demselben Abtastintervall `nvidia-smi`
abgefragt. Die zusätzliche GPU-Anforderung ist der einzige Deployment-Unterschied.

| Messlauf | CPU Tokens/s | GPU Tokens/s |
|---|---:|---:|
| 1 | 24.25 | 176.40 |
| 2 | 23.55 | 173.62 |
| 3 | 24.72 | 174.33 |
| Median | **24.25** | **174.33** |

Das Verhältnis der ungerundeten Mediane beträgt **7,19×**. Verglichen wird
ausschließlich die warme Token-Generierung aus `eval_count / eval_duration`,
nicht die End-to-End-Latenz. Der erste CPU-Warm-up dauerte insgesamt 6,99 s,
der erste GPU-Warm-up 69,28 s. Beide sind vom Median ausgeschlossen. Die lange
erste GPU-Anfrage gehört zum beobachteten Lade-/Initialisierungsaufwand und
darf beim Bewerten interaktiver Nutzung nicht unterschlagen werden.

GPU-Nachweise für `qwen2.5:1.5b`:

- Logs: `offloaded 29/29 layers to GPU`, Modell- und KV-Puffer auf `CUDA0`.
- `ollama ps`: `100% GPU`, Kontext 2048. Das bezeichnet die Modellplatzierung,
  nicht die Auslastungsanzeige der GPU.
- `/api/ps`: `size_vram = 1108565032` Bytes, etwa 1.057 MiB; CPU-Reihe: 0 Bytes.
- `nvidia-smi`: `/usr/lib/ollama/llama-server` mit 1.186 MiB GPU-Speicher.
- Zehn Samples während der drei GPU-Messläufe: GPU-Auslastung bis 95 %, Median
  95 %. Das sind hostweite Werte einschließlich der grafischen Oberfläche;
  bereits während der CPU-Reihe lag deren Median bei 22 %. Die Zuordnung zur
  Inferenz stützt sich daher zusätzlich auf Prozess, VRAM und CUDA-Offload.

Zusätzliche kurze Inferenztests bestätigten GPU-VRAM für alle vorhandenen
Modelle: `qwen2.5:0.5b` 456.382.217 Bytes, `smollm2:135m` 332.545.391 Bytes und
`qwen2.5:1.5b` 1.108.565.032 Bytes. Die Modell-Digests blieben gegenüber dem
gesicherten Vorher-Zustand unverändert. Es wurde kein Modell gelöscht oder neu
gezogen. Ollama bleibt unprivilegiert und ausschließlich als ClusterIP erreichbar.

### Vorübergehender GPU-Admission-Fehler nach Cluster-Neustart

Am 29.11.2026 wurden Kubernetes-Ereignisse und die laufenden Container-Logs
nach dem letzten Cluster-Neustart gelesen. Alle folgenden Uhrzeiten sind
Europe/Berlin (CET, UTC+1):

| Zeitpunkt | Beobachtung |
|---|---|
| 10:33:58 | Ollama-Pod `ollama-599d4fd6d5-j5hbt`: `UnexpectedAdmissionError`, `Allocate failed due to no healthy devices present; cannot allocate unhealthy devices nvidia.com/gpu, which is unexpected` |
| 10:34:00 | Das NVIDIA Device Plugin startet seinen gRPC-Server und registriert `nvidia.com/gpu` wieder erfolgreich bei kubelet. |
| 10:34:19 | Ersatz-Pod `ollama-599d4fd6d5-qg29l` wird durch das bestehende ReplicaSet eingeplant; Container wird erstellt und gestartet. |
| 10:34:20–21 | Kurzzeitige Readiness-Timeouts während des Ollama-Starts. |
| Prüfung danach | Ollama `1/1 Running`, null Container-Neustarts im Ersatz-Pod; Node meldet wieder eine zuweisbare GPU; Modell-PVC weiterhin `Bound`, alle drei Pull-Jobs abgeschlossen. |

Die Ereignisfolge spricht für ein temporäres Rennen beim Wiederanlauf:
Ollama wurde zugelassen, bevor das Device Plugin die GPU wieder als gesund
bereitgestellt hatte. Die genaue Ursache dieser Reihenfolge ist damit nicht
abschließend bewiesen. Das bestehende Deployment ersetzte den fehlgeschlagenen
Pod automatisch; ein geändertes Image oder Deployment war dafür nicht nötig.
Die aktuellen Ollama-Logs bestätigen `CUDA0`, RTX 3060 und
`offloaded 29/29 layers to GPU`; ein vorhandener Generate-Aufruf wurde mit
HTTP 200 abgeschlossen. Für diese Dokumentation wurde keine neue Inferenz
ausgelöst und keine Reparatur am Cluster vorgenommen.

Der Fehler ist von dem oben beschriebenen, bereits behobenen NVML-Suchpfadfehler
zu unterscheiden. Frühere Admission-Ereignisse desselben Tages um 02:01:12 und
09:37:28 sind ebenfalls noch vorhanden. Der Plugin-Pod hat insgesamt elf
Container-Neustarts einschließlich der historischen acht aus der Erstinstallation;
das ist nicht die Neustartzahl des aktuellen Ollama-Pods. Die erfolgreiche
Erholung des letzten Starts ist kein Nachweis, dass jeder künftige Neustart
ohne vorübergehende Fehler abläuft.

Read-only-Prüfung bei erneutem Auftreten:

```sh
kubectl --kubeconfig=cluster/kubeconfig -n ai get pods,pvc
kubectl --kubeconfig=cluster/kubeconfig -n ai get events --sort-by=.metadata.creationTimestamp
kubectl --kubeconfig=cluster/kubeconfig get nodes \
  -o custom-columns='NAME:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'
kubectl --kubeconfig=cluster/kubeconfig -n kube-system logs \
  -l app.kubernetes.io/name=nvidia-device-plugin --tail=60
```

### Grenzen und nächster Meilenstein

Der Host-Treiber und Toolkit bleiben Voraussetzungen; das Skript pinnt den
hier geprüften Stand und muss nach einem Treiber-/Toolkit-Update überprüft
werden. kind ist ein privilegierter Docker-Node: Die Vorbereitung ersetzt keine
Produktionsinstallation auf dedizierten GPU-Nodes. Die kopierten Dateien bleiben
im laufenden Node erhalten, müssen nach dessen Neuaufbau erneut bereitgestellt
werden. Ein vollständiger Neuaufbau mit GPU und Erhalt externer Modelldaten ist
noch nicht getestet und wird im bestehenden Cluster nicht erzwungen.

Cloudflare, Traefik, Monitoring und MCP-RBAC bleiben unverändert. MCP erhält
keine zusätzlichen Rechte für `ai`. Die bestehenden Architektur-Grafiken zeigen
weiterhin die Web-Plattform; die AI-/GPU-Erweiterung ist oben separat beschrieben.
Die GPU-Zuweisung und GPU-Inferenz sind jetzt nachgewiesen. Als nächster
Meilenstein folgt ein eigener Kubernetes-Operator in Go zur automatisierten
Modellverwaltung. Dieser Operator ist hier noch nicht implementiert.

## Open WebUI: lokale Chatplattform

Stand 29.11.2026: Open WebUI ist nach geprüftem Plan und ausdrücklicher Freigabe
lokal bereitgestellt und abgenommen. Der Admin hat sein initiales Passwort
geändert und zwei reguläre Benutzer angelegt; beide können sich unabhängig
anmelden und nach Modellfreigabe mit eigenen Gesprächskontexten chatten.
Ein kontrollierter Austausch ausschließlich des Open-WebUI-Pods hat den
Datenerhalt bestätigt. Die vorhandene Ollama-/GPU-Konfiguration in `ai/main.tf`
bleibt unverändert. Inzwischen ist ausschließlich Open WebUI über Access-
geschütztes HTTPS veröffentlicht; Ollama bleibt privat. Siehe
[Veröffentlichung und externe Abnahme](#veröffentlichung-und-externe-abnahme).

### Bereitstellung und Versionsprüfung

`ai/open-webui.tf` ergänzt vier Ressourcen im vorhandenen Namespace `ai`:

| Ressource / Einstellung | Wert |
|---|---|
| Deployment | `open-webui`, eine Replica, `Recreate` |
| Image | `ghcr.io/open-webui/open-webui:v0.13.5@sha256:e0dc5a8bf5c71cadf339d1e7b9408b357da75fb2854f82cad57a1609fadf2a22` |
| Service | `open-webui`, ausschließlich `ClusterIP`, Port 8080 |
| CPU | Request 500m, Limit 2 |
| RAM | Request 1 GiB, Limit 2 GiB |
| Daten | Eigener PVC `open-webui-data`, 10 GiB, `standard`, `ReadWriteOnce`, Mount `/app/backend/data` |
| Löschschutz | `prevent_destroy = true` am PVC und am Credential-Secret |
| Backend | `http://ollama.ai.svc.cluster.local:11434` |
| Authentifizierung | `WEBUI_AUTH=true`, initialer Admin aus Secret |
| Registrierung | `ENABLE_SIGNUP=false`, auch nach Neustarts; weitere Konten durch den Admin |
| Probes | Startup und Readiness über `/ready`, einschließlich Datenbankprüfung |

Das [stabile Release v0.13.5](https://github.com/open-webui/open-webui/releases/tag/v0.13.5)
wurde am 25.11.2026 veröffentlicht und am 29.11.2026 über die GitHub-Release-API
als nicht vorab veröffentlichtes Release geprüft. Der Digest des OCI-Image-Index
wurde direkt aus der GHCR-Registry gelesen und durch SHA-256 des Antwortinhalts
gegen `Docker-Content-Digest` bestätigt. Der Index enthält Linux/amd64 und
Linux/arm64; das amd64-Manifest hat den Digest
`sha256:ef26f62787fd9b350cf9f9554f20e8d0caf2d0e6f6c351d1558b24c98633986a`.
Geprüft wurden außerdem Admin-Bootstrap und `/ready` im
[Quellcode dieser Version](https://github.com/open-webui/open-webui/blob/v0.13.5/backend/open_webui/main.py).
Die Release-/Manifest- und Konfigurationsprüfung wurde anschließend durch
Installation, API-Prüfungen und die unten dokumentierte persönliche Abnahme
ergänzt. Ein Container-Schwachstellenscan wurde nicht durchgeführt.

`Recreate` vermeidet parallele Instanzen mit derselben lokalen SQLite-Datenbank.
Die Startup-Probe erlaubt bis zu 15 Minuten für den Anwendungsstart;
Deployment-Fortschritt und Terraform-Timeout berücksichtigen zusätzlich den
ersten Image-Download. Open WebUI fordert keine GPU an; die bestehende
GPU-Zuweisung an Ollama bleibt unverändert.

### Lokale Secrets und sicherer Admin-Bootstrap

Zuerst die vorhandene lokale GPU-Konfiguration beibehalten: In diesem Cluster
muss `ai/gpu.auto.tfvars` weiterhin `enable_gpu = true` enthalten. Ein neuer
Checkout benötigt diese lokale Einstellung vor dem ersten Plan, wie im
GPU-Abschnitt beschrieben.

Für einen neuen Checkout einmalig vom Repository-Root aus ausführen. Die
E-Mail-Adresse wird interaktiv abgefragt; Passwort und Secret Key werden mit
Pythons kryptographischem Zufallsgenerator erzeugt. Eine existierende Datei
wird nicht überschrieben. Keine realen Werte in Terraform-Code oder Shell-
Argumente eintragen:

```sh
python3 - <<'PY'
import json
import os
import secrets
from pathlib import Path

path = Path('ai/open-webui.auto.tfvars.json')
if path.exists():
    raise SystemExit('Datei existiert bereits; nicht überschrieben.')
print('Initiale Admin-E-Mail: ', end='', flush=True)
with open('/dev/tty') as terminal:
    email = terminal.readline().strip()
values = {'open_webui_credentials': {
    'admin_email': email,
    'admin_password': secrets.token_urlsafe(32),
    'secret_key': secrets.token_hex(32),
}}
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as stream:
    json.dump(values, stream, indent=2)
    stream.write('\n')
print('Lokale Credential-Datei mit Modus 0600 angelegt.')
PY
```

Die bestehende `.gitignore` ignoriert `*.tfvars.json`. Die Datei wird von
Terraform automatisch geladen, bleibt lokal und muss zusätzlich sicher
außerhalb des Repositorys gesichert werden. Beim aktuellen Review wurde sie
bereits mit der vom Betreiber gewählten Admin-Adresse erstellt. Werte werden
nicht in der Dokumentation oder im Planprotokoll ausgegeben.

`open_webui_credentials` ist `sensitive` und `ephemeral`. Die Daten gelangen
über `kubernetes_secret_v1.data_wo` mit Revision 1 in ein unveränderliches
Kubernetes-Secret; ephemere Werte werden nicht im Terraform-Plan oder State
gespeichert. Die Pod-Spezifikation enthält ausschließlich Secret-Referenzen.
Der Secret Key bleibt über Pod-Neustarts und erneute Applies erhalten;
niemals bei jedem Plan oder Start neu erzeugen. Terraform-Pläne, State und
Kubeconfig bleiben trotzdem vertrauliche lokale Dateien. Ein Kubernetes-Secret
ersetzt keine Verschlüsselung des Datenträgers oder von etcd.

Der [offizielle Headless-Bootstrap](https://docs.openwebui.com/getting-started/advanced-topics/hardening/)
legt vor dem regulären Betrieb den initialen Administrator an, sofern die
Datenbank noch keine Nutzer enthält. Es ist keine öffentliche Erstregistrierung
erforderlich. `ENABLE_SIGNUP=false` gilt bereits beim ersten Start; nach dem
Bootstrap deaktiviert Open WebUI die Registrierung zusätzlich selbst.
`ENABLE_INITIAL_ADMIN_SIGNUP=false` ist kein Ersatz für den Headless-Bootstrap:
In dieser Version kann der erste Nutzer bei leerer Datenbank und aktivem
Loginformular grundsätzlich Admin werden. Deshalb nur mit den vorbereiteten
Credentials starten, lokal weiterleiten und die erfolgreiche Admin-Anlage
prüfen, bevor weitere Personen Zugriff erhalten.

Bei vorhandener Datenbank ändern die Bootstrap-Variablen kein bestehendes
Admin-Passwort. Das Passwort nach der ersten Anmeldung in den Kontoeinstellungen
ändern und im Passwortmanager speichern. Die lokale Datei enthält danach nur
noch das ursprüngliche Bootstrap-Passwort. Weitere Konten über die
Benutzerverwaltung im Admin Panel anlegen und die Rolle `user` vergeben;
öffentliche Registrierung geschlossen lassen.

`ENABLE_PERSISTENT_CONFIG=false` stellt sicher, dass die deklarierten
[Umgebungsvariablen nach Neustarts maßgeblich bleiben](https://docs.openwebui.com/reference/env-configuration/).
Änderungen an globalen Einstellungen in der Admin-Oberfläche können während
der Laufzeit wirken, bleiben aber nicht über Neustarts erhalten. Nutzerkonten
und Chats bleiben davon unberührt und liegen auf dem PVC.

Das Secret ist zusätzlich `immutable`; Credential-Änderungen erfordern eine
gesondert geprüfte Migration. Änderungen an der lokalen Datei rotieren weder
das bestehende Secret noch ein bestehendes Admin-Passwort automatisch.
`WEBUI_SECRET_KEY` nicht beiläufig ändern: Sessions und verschlüsselte Daten
können davon abhängen. Datenbank und Secret Key gemeinsam sichern und
wiederherstellen.

### Validierung und Installation nach Freigabe

Vom Repository-Root aus:

```sh
terraform -chdir=ai init -lockfile=readonly
terraform fmt -check -recursive
terraform -chdir=ai validate
(umask 077; terraform -chdir=ai plan -input=false -detailed-exitcode \
  -out=open-webui.tfplan)
terraform -chdir=ai show -no-color open-webui.tfplan
```

**Nach einem Plan mit Änderungen stoppen und Freigabe einholen.** Beim Erstaufbau
wurden ausschließlich vier neue Open-WebUI-Ressourcen geplant, keine Änderungen
oder Löschungen vorhandener AI-Ressourcen. Nach erneuter Prüfung des unveränderten
Plans wurde der folgende Apply ausdrücklich freigegeben und ausgeführt:

```sh
terraform -chdir=ai apply open-webui.tfplan
```

Auch beim Apply des gespeicherten Plans muss die lokale Datei mit denselben
ephemeren Credentials vorhanden sein. Bei Änderungen seit der Planprüfung
einen neuen Plan erstellen und erneut freigeben lassen. Kein `-target` verwenden.
Der inzwischen angewendete Erstinstallationsplan ist veraltet und darf nicht
erneut verwendet werden. Im aktuellen laufenden Cluster wird bei der
Driftprüfung Exitcode 0 ohne Änderungen erwartet; Exitcode 2 bedeutet geplante
Änderungen und Exitcode 1 einen Fehler. Die abschließende Abnahme hat keinen
weiteren Apply ausgeführt.

### Zugriff und lokale Service-Diagnose

Die Installation läuft bereits mit aktiviertem HTTPS-Profil. Für den Browser
den [externen Access-Zugang](#veröffentlichung-und-externe-abnahme) oder zur
lokalen Diagnose den [privaten HTTPS-Zugang](#lokaler-browserzugang-mit-exakter-https-origin)
verwenden. Die folgenden direkten HTTP-Befehle dienen der Service-Diagnose
beziehungsweise der ursprünglichen Erstinstallation vor dem HTTPS-Profil:

```sh
kubectl --kubeconfig=cluster/kubeconfig -n ai rollout status deployment/open-webui --timeout=20m
kubectl --kubeconfig=cluster/kubeconfig -n ai get pods,pvc,svc
kubectl --kubeconfig=cluster/kubeconfig -n ai logs deployment/open-webui --tail=100
kubectl --kubeconfig=cluster/kubeconfig -n ai port-forward \
  --address=127.0.0.1 svc/open-webui 8080:8080
```

In einem zweiten Terminal kann `curl --fail http://127.0.0.1:8080/ready` die
direkte Service-Bereitschaft prüfen. Für die Browser-Anmeldung gilt inzwischen
die exakte HTTPS-Origin. Das vom Admin geänderte Passwort beziehungsweise die
eigenen Benutzer-Zugangsdaten bleiben gültig.
Die lokale Credential-Datei enthält weiterhin nur das ursprüngliche Bootstrap-
Passwort und ermöglicht nach dessen Änderung keine aktuelle Admin-Anmeldung.
Nur für die erste Anmeldung bei einem Neuaufbau lässt es sich lokal im eigenen
Terminal anzeigen; nicht in Tickets oder Chat kopieren:

```sh
python3 - <<'PY'
import json
with open('ai/open-webui.auto.tfvars.json') as stream:
    credentials = json.load(stream)['open_webui_credentials']
print('Admin:', credentials['admin_email'])
print('Initiales Passwort:', credentials['admin_password'])
PY
```

Bei einem Neuaufbau vor der Nutzung im Startprotokoll die erfolgreiche
Admin-Anlage prüfen, dann mit dem vorbereiteten Konto anmelden.
Unter den Verbindungen darf nur die
interne Ollama-URL aktiv sein. `ENABLE_OPENAI_API=false` und
`ENABLE_OPENAI_API_PASSTHROUGH=false` deaktivieren den OpenAI-API-Zugriff;
es werden keine externen Provider oder API-Keys konfiguriert. `OFFLINE_MODE=true`
unterbindet automatische Modell-Downloads und Versionsabfragen durch Open WebUI.
Das ist keine Netzwerk-Egress-Sperre. Beim Start meldet die optionale RAG-Funktion
ein fehlendes lokal zwischengespeichertes SentenceTransformer-Embedding-Modell
(`LocalEntryNotFoundError`). Der normale Ollama-Chat ist erfolgreich geprüft;
RAG-/Audio-Funktionen sind nicht Teil dieser Abnahme. Es wurden keine Modelle
dafür heruntergeladen und keine weiteren Komponenten installiert.

Seit der separat genehmigten Veröffentlichungsphase gibt es einen proxied
Open-WebUI-DNS-Eintrag und eine Access-geschützte Tunnel-Route. Es gibt keinen
NodePort. Metrics Server ist inzwischen ausschließlich clusterintern
bereitgestellt. Der Service und Traefik bleiben ClusterIP;
nur der Tunnel stellt den HTTPS-Ingress extern bereit. Port-Forwards werden
nur an Loopback gebunden. Seit Aktivierung des HTTPS-Profils tragen die
Anmeldecookies `Secure`.

### Modellfreigaben für reguläre Benutzer

Eine verfügbare Ollama-Verbindung allein stellt noch keine Modellfreigabe für
reguläre Open-WebUI-Benutzer sicher. Der Admin muss die Modelle in der
Modellverwaltung für die gewünschten Benutzer beziehungsweise Gruppen freigeben.
Für den geprüften lokalen Betrieb wurden alle drei vorhandenen Modelle mit
Leserecht für alle Benutzer freigegeben. Die Datenbank enthält dafür drei
`access_grant`-Einträge mit `resource_type=model`, `principal_type=user`,
`principal_id=*` und `permission=read`. Das erteilt keine Admin-Rolle und öffnet
nicht die Registrierung.

Nach der Freigabe haben beide regulären Benutzer die Modellauswahl und separate
Chats persönlich geprüft. Konten, Modelle und diese Zugriffsfreigaben liegen
in der persistenten Open-WebUI-Datenbank. `ENABLE_PERSISTENT_CONFIG=false`
betrifft globale Konfigurationseinstellungen; die Modellfreigaben blieben beim
Pod-Austausch nachweislich erhalten.

### Bekannte Einschränkung: Tool-Calling mit SmolLM2

Bei Werkzeugaufrufen protokolliert das Backend für `smollm2:135m`:
`registry.ollama.ai/library/smollm2:135m does not support tools`.
Das ist eine Ablehnung der Werkzeuganforderung durch dieses Modell; eine
Modellfreigabe ergänzt keine Tool-Unterstützung. SmolLM2 daher ohne
Tool-Calling verwenden und Werkzeuge für den betreffenden Chat ausschalten.
Die Chatfunktion und die Berechtigung zur Modellauswahl sind separat von
Tool-Calling zu beurteilen. Es wurden keine Ollama-, Modell- oder GPU-
Änderungen als Umgehung vorgenommen; Tool-Calling ist nicht Teil des
erfolgreichen Funktionsnachweises.

### Abnahme und Persistenznachweis am 29.11.2026

Die persönliche Browser-Abnahme durch den Betreiber bestätigte das geänderte
Admin-Passwort, zwei reguläre Konten mit unabhängigen Anmeldungen, die
Modellfreigabe und getrennte Chats mit eigenen Gesprächskontexten. Die technische
Abnahme ergänzte danach einen kontrollierten Pod-Austausch und einen
datensparsamen Vorher-/Nachher-Vergleich:

| Prüfung | Ergebnis |
|---|---|
| Erstinstallation nach Freigabe | `4 added, 0 changed, 0 destroyed`; initiale Admin-Anlage und authentifizierte Chatantwort über Open WebUI/Ollama erfolgreich |
| Kontrollierter Neustart | Nur den vorhandenen Open-WebUI-Pod regulär gelöscht; dasselbe ReplicaSet erzeugte einen neuen Pod. Keine Änderung der Deployment-Spezifikation, kein Terraform Apply. |
| Bereitschaft danach | Neue Pod-UID, `1/1 Ready`, Startup-/Readiness-Probes bestanden, keine Container-Neustarts; `/ready` HTTP 200 |
| Datenträger und Secret | PVC-/PV- und Secret-UIDs unverändert; eigener PVC weiterhin `Bound`, 10 GiB; Secret-Inhalt unverändert |
| Konten / Passwort | Drei Konten: ein Admin und zwei Benutzer mit Rolle `user`; Authentifizierungsdaten unverändert. Das Admin-Passwort unterscheidet sich weiterhin vom ursprünglichen Bootstrap-Passwort; keine erneute Admin-Erstellung. |
| Chats | Vier Chats und 20 Nachrichten einschließlich Besitzerzuordnung inhaltlich unverändert |
| Modelle / Freigaben | Drei Modelle, drei Modellhistorien und drei Zugriffsfreigaben unverändert |
| Datenbank | SQLite `quick_check` vor und nach dem Austausch `ok` |
| Authentifizierung | Weiterhin aktiv, Registrierung geschlossen und Onboarding abgeschlossen |
| Bestandsschutz | Alle übrigen Pod-UIDs und Neustartzähler sowie bestehende Ressourcen-Spezifikationen unverändert; GPU weiterhin bei Ollama |
| Terraform | Vollständige AI- und Cluster-Pläne nach dem Austausch: Exitcode 0, keine Änderungen; `fmt` und AI-`validate` erfolgreich |
| Lokaler Zugriff | Port-Forward nach Pod-Austausch wieder auf `127.0.0.1:8080` gestartet; kein öffentlicher Ingress |

Verglichen wurden Prüfsummen der stabilen Datensatzfelder von `auth`, `user`,
`chat`, `chat_message`, `model`, `access_grant`, `group`, `group_member` und
`model_history`. Flüchtige Aktivitäts-/Lesezeitpunkte waren ausgenommen.
Passwörter, E-Mail-Adressen, Nutzernamen und Gesprächsinhalte wurden nicht
in Prüfprotokolle oder Git exportiert. Die erneute Browser-Anmeldung mit den
persönlichen Benutzerpasswörtern war kein Teil dieses automatisierten
Persistenzvergleichs; dafür gilt die oben ausgewiesene persönliche Abnahme.

### Datenerhalt und Grenzen des Löschschutzes

`prevent_destroy` blockiert Terraform-Löschungen und Ersetzungen des PVC,
solange der Ressourcenblock in der Konfiguration bleibt. Es schützt nicht
gegen manuelles `kubectl delete`, entfernte Ressourcenblöcke, Namespace-Löschung,
Node-Verlust oder `kind delete cluster`. Die vorhandene lokale StorageClass
ist keine externe Datensicherung; vor solchen Aktionen ein konsistentes Backup
der gesamten Daten unter `/app/backend/data` und des Secret Keys erstellen.
Bei SQLite den Schreibzugriff für die Sicherung kontrolliert unterbrechen
oder ein geeignetes SQLite-Backupverfahren nutzen. Ein Export einzelner Chats
ersetzt kein vollständiges Backup.

### Ergänzende Prüfgrenzen und Git-Schutz

- `terraform fmt -check -recursive` und `validate` für `ai/`, `cluster/` und
  `apps/`: erfolgreich.
- Vollständiger `cluster/`-Plan: keine Änderungen.
- Bei der ursprünglichen lokalen Open-WebUI-Abnahme war der vollständige
  `apps/`-Driftplan mangels Cloudflare-Variablen noch offen. Die unten
  dokumentierten HTTPS-Phasen haben diesen Nachweis inzwischen ergänzt.
- Der Erstinstallationsplan und seine lesbare Ausgabe bleiben lokale,
  ignorierte Dateien mit Modus `0600`. Ihre Inhalte wurden auf die konkreten
  Bootstrap-Credential-Werte und deren Base64-Kodierung geprüft: keine Treffer.
  Der Plan ist nach dem Apply veraltet. Das aktuelle Driftprotokoll
  `open-webui-acceptance.tfplan.txt` bleibt ebenfalls lokal und Git-ignoriert.
- Bei der abschließenden Abnahme blieben `ai/main.tf`, `ai/open-webui.tf`, GPU-Vorbereitung,
  Provider-Lockdateien, `cluster/`, `apps/` und `labs/ollama/` sind unverändert.
  Der vorhandene unversionierte Ordner `labs/kunde-a/` wurde nicht verändert.
- Die Abnahme ändert nur README und Deployment-Dokumentation. Zugangsdaten,
  Terraform-States, Pläne, Datenbankdateien und Kubeconfigs bleiben außerhalb
  des Commits. Der Merge von PR #14 wurde nach erfolgreicher persönlicher
  Abnahme und unter der Bedingung fehlerfreier technischer Prüfungen gesondert
  freigegeben; er erteilt keine Freigabe für weitere Infrastrukturänderungen.

## Open WebUI: HTTPS und Cloudflare Access

Stand 30.11.2026: Für PR #15 sind Staging und die private
Production-Phase nach jeweils geprüftem Plan ausdrücklich freigegeben und
angewendet. Das Produktionszertifikat und der private HTTPS-Ingress für
`openweb.motion1.de` wurden mit vollständiger TLS-Validierung geprüft.
Die produktiven AI-NetworkPolicies und das HTTPS-Profil sind nach einer
weiteren ausdrücklichen Freigabe aktiviert und abgenommen.
Anschließend wurde die Veröffentlichung separat genehmigt und mit exakt
einem neuen DNS-Eintrag und einer Tunnel-Änderung ohne Löschungen angewendet.
**Die persönliche externe Browser-Abnahme ist am 30.11.2026 erfolgreich
abgeschlossen.** Der Betreiber bestätigte Access, E-Mail-PIN, bestehende
Open-WebUI-Anmeldung, Chatverläufe, Modellzugriff und KI-Antworten.
Die bestehenden Open-WebUI-Konten, Chats und Modellrechte bleiben erhalten.
Access erlaubt ausschließlich das vom Betreiber bestätigte erreichbare
Postfach, das zugleich als ACME-Kontaktadresse verwendet wird. Diese Access-
Identität ändert keine Anmeldeadresse oder Rolle eines Open-WebUI-Kontos.

### Zuständigkeiten und Zugriffsschutz

- `apps/open-webui-https.tf` verwaltet Access, einen eingebauten E-Mail-PIN-
  Login, eigene DNS-01-/TLS-Ressourcen im Namespace `ai`, den HTTPS-Ingress
  und den zusätzlichen DNS-Eintrag. Namespace, Anwendung und Service bleiben
  im Terraform-State von `ai/`; `apps/` liest sie nur als Datenquellen.
- Access hat genau eine Allow-Policy mit einer expliziten E-Mail-Adresse,
  einer Sitzungsdauer von acht Stunden und ausschließlich dem E-Mail-PIN-IdP.
  Es gibt keine Domain-Wildcards, keine allgemeine Freigabe, keine Service-
  Token-Freigabe und keine Bypass-Policy. HttpOnly und Binding-Cookie sind
  aktiviert; Preflight-Bypass ist deaktiviert.
  Der Betreiber hat den Postfachzugriff auf die ACME-Kontaktadresse bestätigt;
  nur diese Adresse wurde lokal für Access hinterlegt. Eine rein lokale
  Open-WebUI-Anmeldekennung genügt nicht für den PIN-Empfang.
- Der bestehende Tunnel erhält in der inzwischen aktivierten Phase `publish`
  eine zusätzliche Route.
  Sie verwendet HTTPS zu Traefik, SNI und HTTP-Host `openweb.motion1.de`,
  `no_tls_verify=false` und eine verpflichtende Prüfung des Access-JWTs durch
  cloudflared mit Teamname und AUD dieser Anwendung. Die bestehende
  `lab.motion1.de`-Route und die abschließende 404-Regel bleiben erhalten.
  Siehe [Cloudflare-Origin-Parameter](https://developers.cloudflare.com/tunnel/reference/origin-parameters/).
- Access ist ein zusätzlicher Zugangsschutz. Die Anmeldung in Open WebUI
  sowie dessen Benutzer- und Modellberechtigungen bleiben bestehen.
  Trusted-Header-Login oder SSO in Open WebUI werden nicht aktiviert.

Die neue Route zeigt ausschließlich auf den Open-WebUI-Ingress. Es werden
keine DNS- oder Tunnel-Routen für Ollama, Grafana, Prometheus oder die
Kubernetes-API angelegt. Traefik bleibt ClusterIP; die API bleibt an Loopback.

### Lokale Eingaben und kontrollierte Token-Rotation

Die Zugangsdaten liegen außerhalb des Repositorys in
`~/.config/kubernetes-ai-iac/cloudflare.env` mit `0600`, das Verzeichnis mit
`0700`. Vor jedem `apps/`-Plan müssen sie in derselben Shell geladen werden:

```sh
set +x
set -a
source "$HOME/.config/kubernetes-ai-iac/cloudflare.env"
set +a
```

Erforderlich sind `CLOUDFLARE_API_TOKEN`, `TF_VAR_cloudflare_account_id`,
`TF_VAR_cloudflare_zone_id`, `TF_VAR_cloudflare_dns01_api_token` und
`TF_VAR_acme_email`. Keine Shell-Traces, `env`-Ausgaben oder ungefilterten
Plan-JSONs veröffentlichen. Beide Tokens sind aktiv; DNS-, Tunnel-, Access-
Anwendungs-, Policy- und IdP-Abfragen waren erfolgreich. Das Recht
`Access: Identity Providers: Edit` wurde vom Betreiber bestätigt und durch
die erfolgreiche genehmigte Anlage des PIN-IdP praktisch nachgewiesen.
Für die Berechtigungsprüfung wurden keine zusätzlichen Test-IdPs angelegt.

Die Organisations-API liefert mit diesem Token HTTP 403. Der vom Betreiber
bereitgestellte Teamname wird deshalb lokal hinterlegt; der öffentliche
Access-Signaturschlüssel-Endpunkt dieser Teamdomain wurde erfolgreich über
gültiges HTTPS gelesen. Es werden keine zusätzlichen globalen API-Rechte
für diese Abfrage verlangt.

`apps/open-webui.auto.tfvars.json` enthält die eine autorisierte Operator-Adresse
unter `open_webui_access_emails` und den reinen Teamnamen unter
`open_webui_access_team_name`. Die Datei ist Git-ignoriert und hat `0600`.
Reale Werte werden nicht in Dokumentation oder PR übernommen. Access-Regeln
und ACME-Kontaktadressen können in Provider-Ausgaben oder Terraform-State
trotz `sensitive` lesbar sein; alle Plan-/State-Dateien bleiben vertraulich.

Im aktuellen Cluster steht `open_webui_https_stage` dauerhaft auf `publish`.
Für einen vollständigen Neuaufbau diese lokale JSON-Datei mit `0600` anlegen
und bei `staging` beginnen; Platzhalter ersetzen und vorhandene Dateien nicht
überschreiben:

```json
{
  "open_webui_access_emails": ["admin@example.invalid"],
  "open_webui_access_team_name": "team-name",
  "open_webui_https_stage": "staging"
}
```

Der vollständige ursprüngliche `apps/`-Plan zeigte zwei Änderungen an der
ACME-Kontaktadresse der vorhandenen Staging-/Produktions-Issuer. Diese sind
vom Betreiber ausdrücklich freigegeben und im Staging-Apply umgesetzt.
Die ebenfalls freigegebene DNS-01-Token-Rotation erhöhte ausschließlich
`kubernetes_secret_v1.cloudflare_dns01.data_wo_revision` von **1 auf 2**.
Beide bestehenden Issuer verwenden die gewählte neue Kontaktadresse.
Die Revision des Tunnel-Secrets und das Open-WebUI-Credential-Secret blieben
unverändert.

Im Namespace `ai` wurde `open-webui-dns01-token` mit Write-only-Revision 1
angelegt. Beide DNS-01-Secrets wurden ohne Wertausgabe mit dem neuen Token
abgeglichen. Die erfolgreiche Zertifikatsausstellung bestätigt den DNS-01-
Zugriff. Das neue Secret verwendet denselben Token;
der vorhandene namespacegebundene Issuer in `web` wird nicht umgenutzt.
Der Token benötigt DNS Edit und Zone Read für `motion1.de`.

### NetworkPolicy-Befund und vorgesehene Isolation

Im vorhandenen Cluster läuft
`kindest/kindnetd:v20260820-69b56db7`. Die CNI-Konfiguration verwendet `ptp`,
`host-local` und `portmap`. Diese Version enthält zusätzlich den
[NetworkPolicy-Controller aus kube-network-policies](https://github.com/kubernetes-sigs/kind/blob/69b56db7/images/kindnetd/cmd/kindnetd/main.go).
Auf dem Node existieren die nftables-Tabelle `inet kindnet-network-policies`,
die Queue-101-Regeln und ein aktiver NFQUEUE-Listener. Aktuell existieren keine
NetworkPolicies. Die Queue-Implementierung ist **fail-open**; bei Ausfall des
Controllers ist sie keine garantierte Zugriffssperre.

Der praktische Verkehrstest wurde nach gesonderter Freigabe erfolgreich
ausgeführt. Es wurde keine CNI-Migration durchgeführt und kein anderer
Netzwerk-Controller installiert. Lesende Inspektion und aktiver Test bleiben
im Werkzeug getrennt; ein erneuter aktiver Test benötigt eine Freigabe:

```sh
# Nur lesen; bereits ausgeführt:
python3 ai/check-network-policy.py

# Erst nach gesonderter Freigabe für temporäre Testressourcen ausführen:
python3 ai/check-network-policy.py --run-probe
```

Die Probe erzeugt einen eigenen kurzlebigen Namespace, drei kleine Pods mit
dem bereits vorhandenen Open-WebUI-Image und zwei Test-Policies. Sie prüft
zunächst erfolgreiche Verbindungen, dann Ingress-Deny, selektives Allow und
Egress-Deny einschließlich Wiederherstellung. Jeder Zustand muss dreimal
bestätigt werden. Ein `finally`-Block entfernt den Test-Namespace. Es werden
keine bestehenden Pods, PVCs oder Anwendungsdaten verändert. Alle Testfälle
bestanden; der temporäre Namespace einschließlich Pods und Policies wurde
vollständig entfernt. Bei dieser isolierten Staging-Probe wurden die
produktiven AI-Policies noch nicht aktiviert; ihre spätere Abnahme ist unten
dokumentiert.

Der Code-Standard von `ai/network-policies.tf` ist für neue Checkouts zunächst
`enable_ai_network_policies=false`. Im laufenden Cluster sind beide Flags
in der lokalen, ignorierten Datei `ai/open-webui-https.auto.tfvars.json`
dauerhaft aktiviert. Die zwei produktiven Policies setzen folgende Regeln um:

| Ziel | Eingehend | Ausgehend |
|---|---|---|
| Open WebUI | Nur Traefik-Pods im Namespace `web`, TCP 8080 | Nur Ollama TCP 11434 und CoreDNS TCP/UDP 53 |
| Ollama | Nur Open WebUI und die drei bestehenden Model-Pull-Jobs im Namespace `ai`, TCP 11434 | CoreDNS TCP/UDP 53 und öffentliches HTTPS TCP 443 für beauftragte Modell-Pulls; private, Loopback- und Link-local-Zielnetze ausgenommen |

Namespace- und Pod-Selektor für Traefik stehen im selben Peer und gelten
gemeinsam. Die Isolation verändert weder das Ollama-Deployment noch seine
GPU-Zuweisung. Sie ersetzt keine Pod-/Namespace-Zugriffskontrolle und kann
hostseitige privilegierte Zugriffe nicht ausschließen. Vor Veröffentlichung
müssen zusätzlich die konkreten AI-Policies mit erlaubten und unerlaubten
Clients sowie DNS, Modellliste und Chat geprüft werden.

### Sichere Bereitstellungsreihenfolge

Jede Phase benötigt einen vollständigen aktuellen Plan und eine ausdrückliche
Freigabe. Ein späterer Phasenplan ist hier nur eine Vorschau; nach einem Apply
muss wegen des geänderten States neu geplant werden. Kein `-target` verwenden.

1. **Daten sichern und Ausgangslage prüfen.** Konten, Chats, Modellfreigaben,
   PVC-/PV-/Secret-Identitäten und den GPU-Stand protokollieren. Vor einer
   genehmigten Bereitstellung ein konsistentes Datenbank-/Datei-Backup zusammen
   mit dem unveränderten `WEBUI_SECRET_KEY` sichern. Bestehende Website prüfen.
2. **Staging und Access vorbereiten.** `open_webui_https_stage=staging`
   ist der Standard. Dieser Plan enthält den Zugriffsschutz, die genehmigten
   drei Bestandsänderungen sowie eigene Staging-TLS-Ressourcen. Kein neuer
   DNS-Eintrag, kein Tunnel-Routing und kein Open-WebUI-Ingress in dieser Phase.
   Nach einem separat freigegebenen Apply Token-Abgleich ohne Wertausgabe,
   Access-Policy und Staging-Zertifikat mit `Ready=True` prüfen. Staging-
   Zertifikate sind nicht öffentlich vertrauenswürdig und werden nie vom
   Tunnel als Produktions-Origin verwendet.
3. **Produktionszertifikat und privaten Ingress bereitstellen.** Nach erfolgreicher
   Staging-Prüfung `open_webui_https_stage=production` lokal dauerhaft setzen
   und neu planen. Eigener Produktions-Issuer und Zertifikat werden angelegt;
   der Certificate-Waiter fordert `Ready=True`, bevor der HTTPS-Ingress folgt.
   Das Produktionszertifikat lokal mit SNI, Hostname und vollständiger
   Zertifikatskettenprüfung verifizieren. DNS und Tunnel-Route bleiben aus.
4. **Netzwerk und HTTPS-Profil abnehmen.** Diese Phase ist inzwischen nach
   separater Freigabe abgeschlossen, einschließlich praktischer Policy-Tests
   und persönlicher Browser-Abnahme. Bei einem Neuaufbau erst nach Freigabe im AI-Root
   `enable_ai_network_policies=true` und `open_webui_https=true` lokal
   dauerhaft setzen, vollständigen Plan prüfen und separat freigeben.
   Die geplante Änderung startet nur Open WebUI mit `Recreate` neu. Das HTTPS-
   Profil setzt öffentliche URL und CORS exakt auf `https://openweb.motion1.de`,
   beide Cookie-Secure-Flags auf `true` und SameSite auf `lax`. Proxy-Vertrauen
   wird auf den geprüften Traefik-Pod-CIDR `10.244.0.0/24` begrenzt;
   `open_webui_trusted_proxy_cidr` muss zum Node passen. Die Aktivierung dieses
   Profils verlangt im Code gleichzeitig aktivierte AI-Policies.
   Siehe [Open-WebUI-HTTPS-Konfiguration](https://docs.openwebui.com/reference/https/).
   Danach Datenerhalt, Policies, Cookie-Flags, Anmeldung und WebSocket-/Chat-
   Streaming lokal über HTTPS prüfen. HTTP-Port-Forward ist dann kein
   vollwertiger Browser-Anmeldeweg mehr; Secure-Cookies nicht dafür abschalten.
5. **Externe Freigabe gesondert genehmigen.** Erst nach gültigem Produktions-
   zertifikat, erfolgreichem Netzwerktest, HTTPS-Abnahme und geprüftem Access
   `open_webui_https_stage=publish` dauerhaft setzen und erneut planen. Der
   Tunnel hängt vom HTTPS-Ingress ab und erzwingt Access-JWT-Prüfung; DNS wird
   erst nach Tunnel-Konfiguration und Ingress angelegt. Die Veröffentlichung
   wurde inzwischen nach separater Freigabe vorgenommen, mit exakt einem
   neuen DNS-Eintrag, einer Tunnel-Änderung und null Löschungen.
6. **Externe Abnahme.** Ohne Sitzung muss Access greifen; nicht erlaubte
   Identitäten müssen abgewiesen werden. Der erlaubte Admin muss zusätzlich
   die reguläre Open-WebUI-Anmeldung passieren. Connector-Zugriff ohne gültige
   Access-Assertion muss scheitern. Chats, Modellfreigaben, Streaming und
   Secure-Cookies sowie weiterhin HTTP 200 mit gültigem TLS für
   `lab.motion1.de` prüfen. Ollama, Monitoring und API bleiben privat.

Für lokale TLS-Prüfungen nach genehmigter Phase 3:

```sh
kubectl --kubeconfig=cluster/kubeconfig -n ai get issuer,certificate,ingress
kubectl --kubeconfig=cluster/kubeconfig -n web port-forward \
  --address=127.0.0.1 svc/traefik 8443:443
# Zweites Terminal: keine Abschaltung der Zertifikatsprüfung.
curl --fail --resolve openweb.motion1.de:8443:127.0.0.1 \
  https://openweb.motion1.de:8443/ready
```

Die Phasenwahl muss nach einem genehmigten Wechsel in einer lokalen,
ignorierten Variablendatei erhalten bleiben. Nach `production` oder `publish`
nicht auf den Standard `staging` zurückfallen: Das würde Löschungen planen.
Analog müssen die AI-Flags nach Aktivierung beibehalten werden. Jeder
unerwartete Bestandswechsel oder jede Löschung bedeutet Stopp und erneute Prüfung.

### Durchgeführte Staging- und Production-Abnahme

| Phase / Prüfung am 29.11.2026 | Ergebnis |
|---|---|
| Konsistentes Backup vor Staging | Vollständiges Datenarchiv mit SQLite-Online-Snapshot und Secret-Key-Wiederherstellungsmaterial. Datei- und Datenbank-Prüfsummen sowie SQLite-Integrität validiert; Archiv `0600`, Backup-Verzeichnis `0700`, außerhalb von Git. Kein Anwendungsneustart nötig. |
| Staging-Plan und freigegebener Apply | Exakt **6 neu, 3 geändert, 0 gelöscht**. Nur die zwei genehmigten ACME-Kontaktänderungen und die DNS-01-Revision betrafen Bestandsressourcen. |
| Access und PIN-IdP | Erfolgreich angelegt und API-geprüft: genau die bestätigte ACME-Postfachadresse, ein PIN-IdP, acht Stunden Sitzung, HttpOnly-/Binding-Cookie, keine allgemeine Freigabe oder Bypass-Policy. |
| CNI-Verkehrstest | Ausgangsverbindungen, Ingress-Deny, selektives Allow und Egress-Deny bestanden; vollständige Testbereinigung bestätigt. |
| Staging-Zertifikat | `Ready=True`; DNS-Name, Staging-CA, Gültigkeit und Schlüsselpaar geprüft. |
| Production-Phasenwahl | Dauerhaft `production` in der lokalen, ignorierten Variablendatei. |
| Neuer vollständiger Production-Plan und freigegebener Apply | Exakt **3 neu, 0 Änderungen, 0 Löschungen**: eigener Produktions-Issuer, Produktionszertifikat und privater HTTPS-Ingress. |
| Produktionszertifikat | `Ready=True`, SAN `openweb.motion1.de`, öffentliche Produktions-CA, gültig bis **27.02.2027, 14:29:01 CET**; privater Schlüssel und Zertifikat passen zusammen. |
| Privater HTTPS-Ingress | Traefik über temporären Loopback-Port-Forward auf 8443 geprüft. `/`, `/ready` und `/api/config` jeweils HTTP 200; System-CA-Vertrauen und Hostname vollständig validiert. `openssl s_client -verify_hostname ... -verify_return_error` meldet Verify-Code 0. |
| Authentifizierung | Über den privaten HTTPS-Ingress weiterhin aktiv, Registrierung geschlossen. |
| Bestandsschutz | Bestehende Ressourcen-Spezifikationen und UIDs, alle Pod-Identitäten und Neustartzähler sowie PVCs unverändert; keine Anwendungsneustarts. Ollama-API erreichbar, drei Modell-Digests und GPU-Zuweisung unverändert. |
| Open-WebUI-Daten | Stabile Datensatz-Prüfsummen von Konten, Authentifizierungsdaten, Chats, Nachrichten, Modellen und Freigaben erhalten. Reguläre Aktivitätszeitstempel sind vom Vergleich ausgenommen. |
| Website | `lab.motion1.de` liefert weiter HTTP 200 mit gültiger TLS-Kette. |
| Grenzen zum Abschluss der Production-TLS-Phase | Zu diesem Zeitpunkt noch keine produktiven AI-Policies und kein Anwendungs-HTTPS-Profil; Aktivierung erfolgte danach separat wie unten dokumentiert. Kein öffentlicher Open-WebUI-DNS-Eintrag und keine Tunnel-Erweiterung. |

Die später separat genehmigte Veröffentlichung und die inzwischen erfolgreich
abgeschlossene externe Browser-Abnahme von PR #15 sind unten dokumentiert.
Die abschließende Merge-Freigabe gilt ausdrücklich bei erfolgreichen Prüfungen
und null geplanten Infrastrukturänderungen; dafür ist kein weiterer Apply nötig.
Gespeicherte Vorschaupläne aus früheren Phasen sind nach jedem weiteren Apply
veraltet und nicht wiederzuverwenden.

### Aktivierung der AI-Policies und des HTTPS-Profils

Die zusätzliche Phase ist am 29.11.2026 nach einem neuen vollständigen AI-Plan
mit exakt **2 neuen NetworkPolicies, 1 Änderung am Open-WebUI-Deployment und
0 Löschungen** angewendet worden.

`ai/open-webui-https.auto.tfvars.json` bleibt lokal, Git-ignoriert und mit
`0600` geschützt:

```json
{
  "enable_ai_network_policies": true,
  "open_webui_https": true,
  "open_webui_trusted_proxy_cidr": "10.244.0.0/24"
}
```

Der Proxy-CIDR wurde mit dem tatsächlichen Node-Pod-CIDR und der Traefik-Pod-IP
abgeglichen. Traefik trägt im Namespace `web` das tatsächliche Label
`app.kubernetes.io/name=traefik`. Namespace- und Pod-Selektor müssen gemeinsam
passen. Nur Open WebUI erhielt durch `Recreate` einen neuen Pod; dieser wurde
mit null Container-Neustarts bereit. Bestehende Authentifizierungs-/Backend-
Werte, Secret-Referenzen, Image, Ressourcen, Probes und PVC-Verknüpfungen blieben
unverändert; URL, CORS, Cookie-Flags und Proxy-Vertrauen wurden ergänzt.

Die tatsächlichen Regeln wurden mit drei kurzlebigen Clients in `ai` und `web`
sowie aus den vorhandenen Anwendungs-Pods geprüft. Alle temporären Clients
wurden anschließend vollständig entfernt:

| Prüfung | Ergebnis |
|---|---|
| Tatsächlicher Traefik → Open WebUI | Privater HTTPS-Ingress und WebSocket-Transport erfolgreich |
| Traefik-Label im falschen Namespace → Open WebUI | Direkter Pod- und Service-Zugriff abgewiesen |
| Namespace `web`, aber falsches Pod-Label → Open WebUI | Abgewiesen |
| Unberechtigte Clients aus `ai`/`web` → Ollama | Direkter Pod- beziehungsweise Service-Zugriff abgewiesen |
| Peer mit dem vorhandenen Model-Pull-Job-Selektor → Ollama | Erlaubt, ohne ein Modell zu ziehen |
| Derselbe Model-Pull-Peer → Open WebUI | Abgewiesen |
| Tatsächliches Open WebUI → CoreDNS und Ollama | DNS und Modellliste mit den drei vorhandenen Modellen erfolgreich |
| Tatsächliches Open WebUI → öffentliches TCP 443 | Abgewiesen; ein uneingeschränkter Kontrollclient erreichte dasselbe Ziel |
| Tatsächliches Ollama → öffentliches TCP 443 | Erlaubt; reiner TCP-Erreichbarkeitstest, kein Modelldownload |

HTTPS-Prüfungen verwendeten durchgehend `openweb.motion1.de` als Hostname/SNI
und die System-CA-Vertrauensprüfung. Bereitschaft und Konfiguration lieferten
HTTP 200; geschützte Kontodaten wiesen unauthentifizierte Anfragen ab.
Die genaue Origin `https://openweb.motion1.de` bestand den CORS-Preflight.
Eine fremde Origin wurde abgewiesen, ebenso deren WebSocket-Upgrade mit
HTTP 403. Mit korrekter Origin gelangen Upgrade 101 und Engine.IO-Handshake.

Die persönliche angemeldete Browser-Abnahme führte der Betreiber durch und
bestätigte alle vier Prüfungen: bestehende Anmeldung, `Secure`-Anmeldecookies,
WebSocket-Status 101 und fortlaufende Chatantwort. Zugangsdaten, Cookies und
Gesprächsinhalte wurden dafür nicht an den Agenten übermittelt. Die wirksamen
Secure-/CORS-/Proxy-Umgebungsvariablen wurden zusätzlich im Pod geprüft.

Nach dem Rollout und nach der Browser-Abnahme wurden die stabilen Prüfsummen
aller ursprünglichen Konten/Authentifizierungsdaten, vier Chats, 20 Nachrichten,
drei Modelle und drei Modellfreigaben abgeglichen: erhalten. PVCs, Credential-
Secret und Schlüssel, GPU-Zuweisung, Ollama-Pod und Modelldigests blieben
unverändert. Alle übrigen Pod-UIDs und Neustartzähler blieben ebenfalls gleich.
`lab.motion1.de` liefert weiter HTTP 200 mit gültigem TLS. Die vollständigen
Pläne von `ai/`, `apps/` und `cluster/` meldeten jeweils Exitcode 0 ohne Drift.
Zum Abschluss dieser Phase blieb `apps/` in `production`; Tunnel/404-Fallback
und das Fehlen eines öffentlichen Open-WebUI-A/AAAA/CNAME-Eintrags wurden
kontrolliert. Danach folgte die separat genehmigte Veröffentlichung.

### Lokaler Browserzugang mit exakter HTTPS-Origin

Der private Diagnosezugriff benötigt unabhängig von der Veröffentlichung eine
lokale Namenszuordnung mit der Browser-Origin `https://openweb.motion1.de` am
Standardport. Der folgende Ablauf wurde mit Chrome und normaler Zertifikats-
prüfung getestet. Er ändert weder öffentliches DNS noch die System-Hosts-Datei.

```sh
# Nur starten, wenn der lokale Forward nicht bereits läuft:
kubectl --kubeconfig=cluster/kubeconfig -n web port-forward \
  --address=127.0.0.1 svc/traefik 8443:443

# In einem zweiten Terminal; separates privates Browserprofil:
google-chrome \
  --user-data-dir="$HOME/.config/kubernetes-ai-iac/browser-https-abnahme" \
  --no-first-run --no-default-browser-check --no-proxy-server \
  --host-resolver-rules="MAP openweb.motion1.de 127.0.0.1:8443" \
  https://openweb.motion1.de
```

Das Browserprofil liegt außerhalb von Git mit Modus `0700`. Für die Anmeldung
gelten die vorhandenen Open-WebUI-Zugangsdaten. Die lokale Namenszuordnung gilt
nur für dieses Browserprofil. Secure-Cookies, Hostname-Prüfung und strikte
Origin-Konfiguration bleiben aktiv; es werden keine Zertifikatsprüfungen
abgeschaltet. Diese Verbindung führt direkt zu Traefik und prüft deshalb
Cloudflare Access nicht. Für die persönliche externe Abnahme einen normalen
Browser ohne diese Resolver-Regel verwenden, wie im folgenden Abschnitt.

### Veröffentlichung und externe Abnahme

Am 29.11.2026 wurde nach erneuter Prüfung von Access, Produktionszertifikat,
aktiven NetworkPolicies, tatsächlichen Traefik-Labels und HTTPS-Profil
`open_webui_https_stage=publish` dauerhaft in der lokalen, Git-ignorierten
Variablendatei gesetzt. Der neue vollständige `apps/`-Plan enthielt exakt:

| Ressource | Aktion |
|---|---|
| `cloudflare_dns_record.open_webui[0]` | Neu: proxied CNAME für `openweb.motion1.de` auf den bestehenden Tunnel |
| `cloudflare_zero_trust_tunnel_cloudflared_config.lab` | Änderung: ausschließlich zusätzliche Open-WebUI-Route |
| Bestehende übrige Ressourcen | Keine Änderung, keine Löschung |

Genau dieser gespeicherte Plan wurde unter der dafür erteilten Freigabe
angewendet: **1 neu, 1 geändert, 0 gelöscht**. Die vorherige Website-Route und
die abschließende 404-Regel sind unverändert. Access war bereits eingerichtet
und das gültige Produktionszertifikat vorhanden, bevor die Route ergänzt und
anschließend der DNS-Eintrag angelegt wurde.

| Technische Prüfung nach Veröffentlichung | Ergebnis |
|---|---|
| Access | Live-API bestätigt unveränderte Anwendung und genau eine explizite E-Mail-Allow-Policy mit PIN-IdP; keine allgemeine Freigabe oder Bypass-Regel. |
| Connector-JWT | Live-Tunnel-API und tatsächlich geladene Konfiguration im Cloudflared-Log stimmen überein: `required=true`, korrekter Teamname und ausschließlich die AUD dieser Access-Anwendung. |
| Origin-TLS | `noTLSVerify=false`, SNI und HTTP-Host exakt `openweb.motion1.de`. Zertifikatskette und Hostname wurden zusätzlich mit dem CA-Zertifikatsspeicher des tatsächlich laufenden Cloudflared-Containers gegen den privaten Traefik-Endpunkt validiert. |
| Ohne Access-Sitzung | `/`, `/ready`, `/api/config`, `/api/models`, `/api/v1/auths/`, `/api/tags`, `/metrics` und `/version` jeweils HTTP 302 zum Access-Login, keine Anwendungsdaten. |
| Gefälschte Berechtigung | Ungültiger Access-Cookie sowie gefälschtes JWT mit nicht freigegebener Identität und falscher Audience als Header: weiterhin HTTP 302 zu Access. Kein Durchreichen zur Anwendung. |
| Externer WebSocket ohne Sitzung | Upgrade-Anfrage mit korrekter HTTPS-Origin wird ebenfalls zu Access umgeleitet; kein Upgrade 101 ohne Access-Sitzung. |
| TLS und bestehende Website | Externe Prüfungen mit normalem DNS und vollständiger Zertifikatsvalidierung. `lab.motion1.de` weiterhin HTTP 200. Produktionszertifikat im Cluster weiterhin `Ready=True` und gültig. |
| Bestand und Daten | Alle Kubernetes-Spezifikationen und UIDs einschließlich Policies, Deployments, Services und PVCs unverändert; sämtliche Pod-UIDs und Neustartzähler gleich. Stabile Prüfsummen aller drei Konten, vier Chats, 20 Nachrichten, drei Modellfreigaben und Modell-Digests unverändert. GPU weiterhin unverändert Ollama zugewiesen. |
| Private Dienste | Nur Website und Open WebUI in Tunnel und Ingress. Ollama und Monitoring bleiben ClusterIP ohne externe IP; Kubernetes-API-Port weiterhin ausschließlich an Loopback gebunden. Keine neuen Routen für diese Dienste. |
| HTTPS-Profil | Exakte URL/Origin, Secure-Cookies, begrenztes Proxy-Vertrauen und Authentifizierung bleiben aktiv; Registrierung und externe KI-Provider deaktiviert. |
| Vollständige Abschlusspläne | `apps/`, `ai/`, `cluster/`: jeweils Exitcode 0, keine Änderungen. `fmt` und `validate` erfolgreich. |

Provider-Refreshs normalisieren einzelne leere Metadaten beziehungsweise
optionale Listen von `null` zu `{}` oder `[]`. Diese Einträge verursachen
keine geplante Infrastrukturänderung; die Live-Spezifikationen wurden zusätzlich
mit dem Ausgangssnapshot verglichen. Es wurde dafür kein Apply ausgeführt.

Die Negativtests prüfen den externen Schutz ohne gültige Access-Identität.
Eine echte Anmeldung einer zweiten, nicht erlaubten Identität und ein isolierter
JWT-Test direkt gegen den Connector wurden damit nicht durchgeführt. Die
verpflichtende Connector-Prüfung ist durch die geladene Konfiguration belegt.
Die authentifizierte externe Ende-zu-Ende-Abnahme hat der Betreiber am
30.11.2026 erfolgreich bestätigt. Für die beiden nicht durchgeführten separaten
Negativtests wird dadurch kein zusätzlicher Nachweis behauptet.

**Externer Browser-Zugriff:**

1. `https://openweb.motion1.de` in einem normalen Browser beziehungsweise
   frischen privaten Fenster öffnen, ausdrücklich ohne die lokale
   `--host-resolver-rules`-Zuordnung des vorherigen Testprofils und ohne
   direkten Traefik-Port-Forward als Ziel.
2. Cloudflare Access mit der bestätigten ACME-Postfachadresse und E-Mail-PIN
   passieren. Nur dieses Postfach ist freigegeben; die beiden regulären
   Open-WebUI-Konten erhalten dadurch keine externe Access-Berechtigung.
3. Anschließend mit dem unveränderten bestehenden Open-WebUI-Konto anmelden.
   Die Access-Postfachadresse ist keine Änderung der Open-WebUI-Anmeldekennung.
   Konten, Chats, Modellrechte, Secure-Cookies, WebSocket und Chat-Streaming
   über den externen Pfad prüfen. Keine PINs, Passwörter oder Cookies teilen.

### Abschließende Abnahme von PR #15 am 30.11.2026

Der Betreiber hat die persönliche externe Browser-Abnahme vollständig als
erfolgreich bestätigt: Cloudflare Access und E-Mail-PIN funktionieren, die
Anmeldung mit dem bestehenden Open-WebUI-Konto gelingt, Chatverläufe und
Modellzugriff sind vorhanden und die KI antwortet. Dieser Nachweis stammt aus
der persönlichen Bedienung über den externen Pfad. Es wurden dafür keine
Zugangsdaten, PINs, Cookies oder Gesprächsinhalte an den Agenten übermittelt.
Die frühere private Browser-Abnahme hatte bereits Secure-Cookies,
WebSocket-Status 101 und Chat-Streaming bestätigt.

| Abschließende technische Prüfung | Ergebnis |
|---|---|
| `cluster/`: vollständiger neuer Plan | Exitcode 0: 0 neu, 0 geändert, 0 gelöscht |
| `apps/`: vollständiger neuer Plan | Exitcode 0: 0 neu, 0 geändert, 0 gelöscht |
| `ai/`: vollständiger neuer Plan | Exitcode 0: 0 neu, 0 geändert, 0 gelöscht |
| Formatierung und Validierung | `terraform fmt -check -recursive` und `terraform validate` für alle drei Roots erfolgreich |
| Lokale Konfiguration | `publish`, aktivierte AI-NetworkPolicies und HTTPS-Profil bleiben dauerhaft in ignorierten Variablendateien erhalten |
| Abschlussänderung | Ausschließlich README, Deployment-Dokumentation und deren Roadmaps; kein Apply, kein Neustart und keine weitere Infrastrukturänderung |

Die vollständigen Abschlusspläne und Protokolle vom 30.11.2026 bleiben lokal,
Git-ignoriert und mit Modus `0600` geschützt. Der gesamte PR einschließlich
Commit-Patches und der abschließende Dokumentations-Diff wurden auf bekannte
lokale Zugangsdaten und deren Base64-Kodierung, private Schlüssel, JWTs sowie
versehentlich versionierte Variablen, Kubeconfigs, States und Plan-Dateien
geprüft: keine Treffer.
Nach erfolgreichen Prüfungen ist das Setzen auf Ready for Review und der Merge
vom Betreiber ausdrücklich freigegeben; anschließend wird `main` synchronisiert.

Bei fehlerhaftem Zugriffsschutz wird sofort ausschließlich die neue Open-WebUI-
Tunnel-Route entfernt; Website-Route, 404-Fallback, Access und TLS-Prüfung bleiben
erhalten. Die vorbereitete lokale Notfallroutine liegt außerhalb von Git.
Ein anschließender Terraform-Rückbauplan muss DNS-/Tunnel-Differenzen ausdrücklich
prüfen; keine Zertifikate, Konten, PVCs oder AI-Policies löschen. Im erfolgreichen
Testlauf war keine Deaktivierung erforderlich.

### Historische Planvorschauen und aktuelle Driftprüfung

Die folgende Tabelle bewahrt die geprüften ursprünglichen Vorschauen vor dem
ersten HTTPS-Apply. Sie sind kumulativ und beschreiben nicht den aktuellen
State nach Staging und Production:

| Root / Phase | Neu | Geändert | Gelöscht |
|---|---:|---:|---:|
| `apps/`, `staging` | 6 | 3 | 0 |
| `apps/`, `production` | 9 | 3 | 0 |
| `apps/`, `publish` | 10 | 4 | 0 |
| `ai/`, damalige lokale Defaults | 0 | 0 | 0 |
| `ai/`, HTTPS-Profil und NetworkPolicies | 2 | 1 | 0 |
| `cluster/` | 0 | 0 | 0 |

Die drei `apps/`-Bestandsänderungen sind ausschließlich die freigegebenen
ACME-Kontaktadressen und die DNS-01-Revision 1 → 2. In `publish` kommt als
vierte beauftragte Änderung die Erweiterung des bestehenden Tunnels hinzu.
Im AI-HTTPS-Plan ändert sich nur das Open-WebUI-Deployment; die zwei Policies
werden neu angelegt. Bestehende Daten- und Modell-PVCs, das Credential-Secret,
Ollama, GPU-Plugin, Pull-Jobs, Traefik, Nginx, Monitoring und die vorhandene
DNS-/Ingress-Konfiguration der Website werden nicht geändert.

Aktuellen Stand prüfen, nach dem Laden der Env-Datei in derselben Shell.
Die lokale Phasenwahl muss dabei `publish` bleiben. Nicht die alten
Staging-/Vorschau-Befehle gegen den inzwischen veränderten State ausführen:

```sh
terraform fmt -check -recursive
terraform -chdir=apps validate
terraform -chdir=ai validate
(umask 077; terraform -chdir=apps plan -input=false -detailed-exitcode \
  -out=open-webui-publish-check.tfplan)
(umask 077; terraform -chdir=ai plan -input=false -detailed-exitcode)
terraform -chdir=cluster plan -input=false -detailed-exitcode
```

Die gespeicherten Pläne, Prüfprotokolle und lokalen Eingaben sind Git-ignoriert
und haben `0600`. Nur Zusammenfassungen ohne Tokens und persönliche Adressen
gehören in PR und Git. Nach der Veröffentlichungsphase melden die vollständigen
Pläne von `ai/`, `apps/` und `cluster/` jeweils Exitcode 0 ohne Änderungen.
Produktive NetworkPolicy-Tests und die private Browser-/Cookie-/Streaming-
Abnahme und die persönliche externe Access-/Browser-Abnahme sind abgeschlossen.
Die erneuten vollständigen Abschlusspläne vom 30.11.2026 melden ebenfalls
keine Infrastrukturänderungen. Der vollständige
ursprüngliche `apps/`-Driftcheck ist durchgeführt; die früher fehlenden
Zugangsdaten blockieren ihn nicht mehr.

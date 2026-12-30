#!/usr/bin/env python3
"""各ツールのGitHub指標(スター数/ライセンス/最終リリース/最終push/アーカイブ)を取得して metrics.json に書く。
使い方:  GITHUB_TOKEN=xxx python scripts/fetch_metrics.py   (トークン無しでも動くが1時間60回まで)
環境変数 LIMIT=N で先頭N件だけ取得(動作確認用)。"""
import json, os, sys, time, urllib.request, urllib.error, datetime

REPOS = {
"GitLab CE":"gitlabhq/gitlabhq","Gitea":"go-gitea/gitea","Jenkins":"jenkinsci/jenkins","Woodpecker CI":"woodpecker-ci/woodpecker",
"Renovate":"renovatebot/renovate","Harbor":"goharbor/harbor","Dagger":"dagger/dagger","act":"nektos/act","Argo Workflows":"argoproj/argo-workflows",
"Playwright":"microsoft/playwright","Cypress":"cypress-io/cypress","Selenium Grid":"SeleniumHQ/selenium","Robot Framework":"robotframework/robotframework",
"k6":"grafana/k6","Locust":"locustio/locust","Apache JMeter":"apache/jmeter","Newman (Postman)":"postmanlabs/newman","Testcontainers":"testcontainers/testcontainers-java",
"WireMock":"wiremock/wiremock","Pact Broker":"pact-foundation/pact_broker","Allure Report":"allure-framework/allure3","Mockoon":"mockoon/mockoon","Appium":"appium/appium",
"Gatling":"gatling/gatling","Toxiproxy":"Shopify/toxiproxy","Schemathesis":"schemathesis/schemathesis",
"SonarQube Community":"SonarSource/sonarqube","Trivy":"aquasecurity/trivy","Semgrep":"semgrep/semgrep","Gitleaks":"gitleaks/gitleaks","OWASP ZAP":"zaproxy/zaproxy",
"Dependency-Track":"DependencyTrack/dependency-track","Keycloak":"keycloak/keycloak","HashiCorp Vault":"hashicorp/vault","OpenBao":"openbao/openbao","Authentik":"goauthentik/authentik",
"Hadolint":"hadolint/hadolint","Checkov":"bridgecrewio/checkov","Syft / Grype":"anchore/syft","Infisical":"Infisical/infisical",
"HedgeDoc":"hedgedoc/hedgedoc","Wiki.js":"requarks/wiki","BookStack":"BookStackApp/BookStack","Outline":"outline/outline","MkDocs Material":"squidfunk/mkdocs-material",
"Zensical":"zensical/zensical","Docusaurus":"facebook/docusaurus","Swagger UI":"swagger-api/swagger-ui","draw.io (diagrams.net)":"jgraph/drawio","Excalidraw":"excalidraw/excalidraw",
"PlantUML Server":"plantuml/plantuml-server","Kroki":"yuzutech/kroki","Penpot":"penpot/penpot","Mermaid CLI":"mermaid-js/mermaid-cli",
"Redmine":"redmine/redmine","OpenProject":"opf/openproject","Plane":"makeplane/plane","Vikunja":"go-vikunja/vikunja","Taiga":"taigaio/taiga-back","Mattermost":"mattermost/mattermost","Zulip":"zulip/zulip",
"Grafana":"grafana/grafana","Prometheus":"prometheus/prometheus","Loki":"grafana/loki","Jaeger":"jaegertracing/jaeger","OpenTelemetry Collector":"open-telemetry/opentelemetry-collector",
"Uptime Kuma":"louislam/uptime-kuma","SigNoz":"SigNoz/signoz","Dozzle":"amir20/dozzle","Vector":"vectordotdev/vector","Sentry (self-hosted)":"getsentry/sentry","Grafana Alloy":"grafana/alloy",
"code-server":"coder/code-server","Backstage":"backstage/backstage","Portainer":"portainer/portainer","Traefik":"traefik/traefik","Caddy":"caddyserver/caddy","LocalStack":"localstack/localstack",
"MinIO":"minio/minio","Mailpit":"axllent/mailpit","PostgreSQL + Adminer":"postgres/postgres","Redis":"redis/redis","Dev Containers":"devcontainers/spec","Dive":"wagoodman/dive",
"Lazydocker":"jesseduffield/lazydocker","Unleash":"Unleash/unleash","GrowthBook":"growthbook/growthbook",
"OpenTofu":"opentofu/opentofu","Argo CD":"argoproj/argo-cd","kind":"kubernetes-sigs/kind","k3s":"k3s-io/k3s","Atlantis":"runatlantis/atlantis","Ansible":"ansible/ansible",
"Helm":"helm/helm","k9s":"derailed/k9s","Packer":"hashicorp/packer",
"Ollama":"ollama/ollama","Open WebUI":"open-webui/open-webui","Langfuse":"langfuse/langfuse","Dify":"langgenius/dify","n8n":"n8n-io/n8n","Appsmith":"appsmithorg/appsmith",
"PocketBase":"pocketbase/pocketbase","Supabase":"supabase/supabase","Directus":"directus/directus","Flowise":"FlowiseAI/Flowise",
"Hoppscotch":"hoppscotch/hoppscotch","Bruno":"usebruno/bruno","Prism (Stoplight)":"stoplightio/prism","OpenAPI Generator":"OpenAPITools/openapi-generator","Kong Gateway":"Kong/kong",
"Flyway":"flyway/flyway","Liquibase":"liquibase/liquibase","CloudBeaver":"dbeaver/cloudbeaver","Metabase":"metabase/metabase",
"Apache Kafka":"apache/kafka","RabbitMQ":"rabbitmq/rabbitmq-server","NATS":"nats-io/nats-server","Valkey":"valkey-io/valkey","Meilisearch":"meilisearch/meilisearch",
"OpenSearch":"opensearch-project/OpenSearch","Temporal":"temporalio/temporal",
"Fluent Bit":"fluent/fluent-bit",
"Fluentd":"fluent/fluentd",
"Grafana Tempo":"grafana/tempo",
"Grafana Mimir":"grafana/mimir",
"Prometheus Alertmanager":"prometheus/alertmanager",
"Elasticsearch + Kibana":"elastic/elasticsearch",
"Graylog":"Graylog2/graylog2-server",
"Gatus":"TwiN/gatus",
"VictoriaMetrics":"VictoriaMetrics/VictoriaMetrics",
"MySQL":"mysql/mysql-server",
"MariaDB":"MariaDB/server",
"MongoDB":"mongodb/mongo",
"FerretDB":"FerretDB/FerretDB",
"ClickHouse":"ClickHouse/ClickHouse",
"Apache Airflow":"apache/airflow",
"dbt Core":"dbt-labs/dbt-core",
"Apache Superset":"apache/superset",
"Qdrant":"qdrant/qdrant",
"SeaweedFS":"seaweedfs/seaweedfs",
"RustFS":"rustfs/rustfs",
"Tekton":"tektoncd/pipeline",
"Flux":"fluxcd/flux2",
"Crossplane":"crossplane/crossplane",
"Pulumi":"pulumi/pulumi",
"Kyverno":"kyverno/kyverno",
"OPA / Gatekeeper":"open-policy-agent/opa",
"Falco":"falcosecurity/falco",
"Istio":"istio/istio",
"Linkerd":"linkerd/linkerd2",
"Cilium":"cilium/cilium",
"cert-manager":"cert-manager/cert-manager",
"Velero":"vmware-tanzu/velero",
"minikube":"kubernetes/minikube",
"Podman":"containers/podman",
# GitHub外(Codeberg/GitLab等)や対象外: Forgejo, Nexus Repository, GlitchTip, Mermaid以外の一部 → 指標なし
}

def get(url):
    req = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json","User-Agent":"devtools-catalog-metrics"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok: req.add_header("Authorization", "Bearer "+tok)
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        if e.code in (403,429): raise SystemExit(f"rate limited / forbidden ({e.code}) at {url}")
        raise

def main():
    out_path = os.path.join(os.path.dirname(__file__), "..", "metrics.json")
    old = {}
    try: old = json.load(open(out_path, encoding="utf-8")).get("tools", {})
    except Exception: pass
    items = list(REPOS.items())
    if os.environ.get("LIMIT"): items = items[:int(os.environ["LIMIT"])]
    tools = dict(old)
    for name, repo in items:
        try:
            r = get(f"https://api.github.com/repos/{repo}")
            if not r: print("404", repo); continue
            rel = get(f"https://api.github.com/repos/{repo}/releases/latest")
            tools[name] = {
                "repo": repo, "stars": r["stargazers_count"],
                "license": (r.get("license") or {}).get("spdx_id") or "不明",
                "pushed": (r.get("pushed_at") or "")[:10], "archived": bool(r.get("archived")),
                "release": (rel or {}).get("tag_name"), "release_date": ((rel or {}).get("published_at") or "")[:10] or None,
            }
            print("ok", name, tools[name]["stars"])
        except SystemExit as e:
            print(e); break
        time.sleep(0.2)
    json.dump({"generated": datetime.date.today().isoformat(), "tools": tools}, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", len(tools), "tools")
if __name__ == "__main__": main()

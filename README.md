# Ticket Triage API

サポート問い合わせを受け付けて、AIでカテゴリ・優先度・返信方針を自動生成するバックエンドです。  
この版は `PostgreSQL` と `JWT認証` まで入れており、インターン選考で見せやすい「認証」「権限制御」「DB」「AI統合」を一通り含みます。

## 30秒で伝わる要点

- 何を解くか: 問い合わせ一次切り分けの遅さを、構造化されたAIトリアージで改善する。
- 何を実装したか: `JWT認証`、`所有者スコープ`、`PostgreSQL永続化`、`AI連携`、`CI` を一貫して実装。
- 学生としての強み: 機能実装だけでなく、権限モデル・例外設計・再現可能な開発環境まで揃えている。

## 面接での60秒説明テンプレ

1. 課題: サポート対応で「どの問い合わせを先に処理するか」が属人的だった。  
2. 設計: チケット本体とトリアージ結果を分離し、JWTでユーザー単位にデータ境界を引いた。  
3. 技術選択: 本番想定は PostgreSQL、開発体験のため Docker + CI + mock AI を用意した。  
4. 成果: セキュリティと運用性を落とさず、小規模でも実務に近いバックエンドを再現できた。

面接で話す補助資料は [docs/INTERVIEW_GUIDE.md](./docs/INTERVIEW_GUIDE.md) に整理しています。

## 設計思想

問い合わせ受付、認証、永続化、AI解析を分離しています。  
同期APIの小規模構成でも、責務分離、ユーザースコープ、DB切替、セキュリティ方針まで説明できる形を優先しました。

### なぜこの設計にしたのか

- 認証を JWT にし、ルート層ではなく依存関係として注入することで、認可ルールをAPI全体に一貫して適用しやすくするため。
- PostgreSQL をデフォルト構成にして、ローカル開発の時点で実務に近い接続設定と Docker 構成を示すため。
- チケットと AI トリアージ結果を分離し、再トリアージや監査をしやすくするため。
- チケットを `created_by_user_id` に紐付け、認証だけでなく「誰のデータを見られるか」まで設計に含めるため。

## 技術スタック

- Python 3.11+
- FastAPI
- SQLAlchemy 2.x
- PostgreSQL 16
- SQLite（テスト用）
- OpenAI互換API / mock provider
- JWT（`PyJWT`）
- Docker / GitHub Actions
- Pytest / Ruff / Black / Mypy

## ディレクトリ構成

```text
.
├── .env.example
├── .github/workflows/ci.yml
├── app
│   ├── api/routes.py
│   ├── core/config.py
│   ├── core/errors.py
│   ├── core/security.py
│   ├── db.py
│   ├── main.py
│   ├── models.py
│   ├── repositories.py
│   ├── schemas.py
│   └── services
│       ├── ai.py
│       ├── auth.py
│       └── domain.py
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml
├── README.md
└── tests
    ├── conftest.py
    ├── test_auth.py
    ├── test_health.py
    └── test_workflow.py
```

## API概要

- `POST /auth/register`: ユーザー登録
- `POST /auth/token`: JWT発行
- `GET /auth/me`: ログインユーザー情報取得
- `GET /tickets`: 自分のチケット一覧取得
- `POST /tickets`: チケット登録
- `GET /tickets/{id}`: 自分のチケット取得
- `POST /tickets/{id}/triage`: AIトリアージ実行
- `GET /tickets/{id}/triage`: トリアージ結果取得

## 最小実装コード例

```python
@router.post("/auth/token", response_model=schemas.TokenResponse)
def issue_token(
    payload: schemas.LoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> schemas.TokenResponse:
    return service.authenticate(payload)
```

## ローカル起動

### Dockerで起動

```bash
cp .env.example .env
docker compose up --build
```

これで `api` と `postgres` が一緒に立ち上がります。

### 手元の PostgreSQL を使って起動

```bash
cp .env.example .env
make install
make run
```

`DATABASE_URL` はデフォルトで `localhost:5432` を向いています。

## テスト

```bash
make test
make lint
make typecheck
```

テストは軽量化のため SQLite を使いますが、本番想定の接続先は PostgreSQL です。  
CI は PostgreSQL サービスを立てて実行します。

## セキュリティ配慮

- 認証は Bearer JWT を利用し、平文パスワードは保存せず `scrypt` でハッシュ化する。
- JWT シークレットは環境変数で管理し、アプリコードに埋め込まない。
- チケット参照は `created_by_user_id` で所有者スコープをかけ、他ユーザーのデータを見えなくする。
- AI API キーは `.env` 経由で注入し、ローカルでは `mock` を使って外部送信なしでも動作確認できる。
- 入力本文は長さ制限を設け、過大ペイロードを防ぐ。

## エラーハンドリング設計

- 認証失敗は `401`、データ未存在は `404`、重複登録は `409`、外部AI障害は `502` に統一する。
- 例外レスポンスには `request_id` を含め、ログやCI実行結果と照合しやすくする。
- DB更新失敗時はロールバックして、中途半端な永続化を避ける。

## CI

GitHub Actions で以下を実行します。

- `ruff check .`
- `black --check .`
- `mypy app tests`
- `pytest`

## サンプルフロー

### 1. ユーザー登録

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "intern@example.com",
    "full_name": "Backend Intern",
    "password": "very-secure-password"
  }'
```

### 2. JWT取得

```bash
curl -X POST http://localhost:8000/auth/token \
  -H "Content-Type: application/json" \
  -d '{
    "email": "intern@example.com",
    "password": "very-secure-password"
  }'
```

### 3. チケット登録

```bash
curl -X POST http://localhost:8000/tickets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{
    "customer_email": "customer@example.com",
    "subject": "Payment failed after card update",
    "body": "The customer updated the card on file but checkout still returns a payment error."
  }'
```

## READMEテンプレとして使う場合の章立て

- 背景 / 課題設定
- コンセプト
- 設計思想
- 認証 / 権限モデル
- 技術スタック
- ディレクトリ構成
- ローカル起動手順
- API仕様
- テスト / CI
- セキュリティ
- 今後の拡張

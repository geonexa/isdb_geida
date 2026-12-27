# Security

## Authentication and sessions

- Django session authentication. The session cookie is `HttpOnly`; in production it is
  also `Secure`, as is the CSRF cookie.
- Every write needs the CSRF token in the `X-CSRFToken` header. The web app reads it from
  the `csrftoken` cookie set by `GET /api/auth/me/` or `GET /api/auth/csrf/`.
- Only emails of the domains in `/admin` → *Allowed email domains* (at first `isdb.org` and `expocitydubai.ae`) can register,
  checked on the server (`apps/accounts/domains.py`). Public mail services such as Gmail can't be added,
  and visitors are never told which organisations have access. They verify their email with a one-time code before they can sign in.
- Administrators can add a person with any email in `/admin`. The account is active at once with a random password nobody
  sees, and the person gets a link to choose their own (once, within 24 hours).
- Every active account can sign in, whatever its email. An account of another domain that was registered earlier but never
  verified can no longer be verified; an administrator can activate it.
- Repeated attempts are limited (`apps/accounts/limits.py`): 10 sign-ins to one account from one address in 15 minutes, 50 to
  one account in an hour, 100 from one address in 15 minutes (the `/admin` sign-in included), 30 new accounts or password
  resets from one address in an hour, and 5 emails to one mailbox in an hour. The counters are in Redis; if it can't be
  reached, the request goes ahead and the problem is logged.
- Passwords are checked by Django's validators and stored with Django's default hasher.

## Authorisation

- Projects are for signed-in users only: every project endpoint answers visitors with 401 ("sign in"), and
  the project pages send them to sign in. Among signed-in users, visibility follows the project's status
  (draft, under review, published) and the user's role; see [Users and roles](../introduction/roles.md). The
  same rules (`apps/projects/access.py`) guard every project endpoint, including analysis runs and their
  files, evidence, the Toolbox, map layouts and data-catalog downloads.
- The project's owner can run analyses and Toolbox tools and review evidence in every status, but edit the record only while it
  is a draft.
- A report shared by link opens without signing in: the link holds a random token, can have an end date and can be revoked.
  It shows that report only.
- The user guide and the case studies are public; use only material that may be published.
- The Analytics workspace is open to every signed-in user.

## Secrets

| Secret | Where it lives | Never |
|---|---|---|
| Django secret key, database password, SMTP password | `backend/.env` on each server | committed to git, printed in logs |
| Service credentials, certificates | `cred/` (git-ignored) or the server's own store | committed to git |

`backend/.env.example` is the template and contains no real values. Production refuses
to start with the development secret key.

## Transport and headers

Apache terminates HTTPS (Let's Encrypt), redirects HTTP to HTTPS and sets
`Strict-Transport-Security` and `X-Content-Type-Options: nosniff`. Gunicorn listens on
`127.0.0.1:8012` only.

## Uploaded files

Uploaded areas are opened with GDAL in a temporary folder, validated and converted to a
geometry; the file itself is not kept. Files added in the Toolbox (up to 200 MB) are kept in `media/tools/uploads/` until
deleted. Run outputs are served only through the API, after
the project permission check.

## Checks before a release

```bash
cd backend
python manage.py check --deploy --fail-level ERROR
```

The release script runs this check and stops if it fails.

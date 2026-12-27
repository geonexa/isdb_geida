# Users and roles

GEIDA uses Django accounts and groups. Groups are created automatically by a database
migration (`projects/0002_user_groups`); administrators assign people to them in
`/admin` → *Users*, where each person has one role: change it on their page, or for several people
at once with the *Action* list.

| Role | How a person gets it | Can |
|---|---|---|
| **Visitor** | Not signed in | Read the public site, the user guide and the case studies, and open a report shared by link. No projects: project pages ask to sign in |
| **User** | Registers with an email of an approved organisation and verifies it, or is added by an administrator | Create projects and edit them while they are drafts; on their own projects, run analyses and Toolbox tools, accept or reject evidence and make reports at any time; use Analytics, export maps |
| **Reviewer** | Member of the group `GEIDA reviewers`, or Django staff | See and edit all projects, publish or return submissions, accept or reject evidence |
| **Staff** | Role set by an administrator, with the tables they may open chosen on their page | Everything a reviewer can, plus those tables in `/admin` |
| **Administrator** | Django superuser | Everything, plus `/admin`: users, groups, reference tables |

## Project visibility

| Project status | Owner | Reviewers | Other users | Visitors |
|---|---|---|---|---|
| Draft | read, edit | read, edit | — | — |
| Under review | read | read, edit, publish, return | — | — |
| Published, shared with GEIDA users (default) | read | read, edit | read | — |
| Published, private | read | read, edit | — | — |

**Edit** means the project record: identity, area, Results Framework and documents. It locks for the owner when the project is
submitted, but the owner can still run analyses and Toolbox tools, review evidence and make reports, before and after
publishing. Other users who can open a project can read its results, not add to them. The API states these rights with each
project (`permissions`: `can_edit`, `can_run`, …), and the pages show buttons accordingly.

## Adding people from other organisations

Only people of the organisations in `/admin` → *Allowed email domains* can register themselves: at first `isdb.org` and
`expocitydubai.ae`.

**To let in a whole organisation**, select *Add allowed email domain* and enter the part of its emails after `@` and its name. It works
at once. Removing a domain stops new accounts; existing ones keep working.

**To let in one person**, open `/admin` → *Users* → *Add user* and
enter their email and name. GEIDA emails them a link to choose a password; it works once, for 24 hours. If it has expired, they use
**Forgot password?** on the sign-in page, or you select them in the list and run *Send a password reset link*.

## Creating the first administrator

```bash
cd backend
conda activate geida
python manage.py createsuperuser
```

Then sign in at `/admin` and set other people's roles. Only administrators change roles; nobody can change their own
role or deactivate themselves, so one administrator always remains.

!!! note "Single sign-on"
    Accounts are local to GEIDA today. Integration with IsDB's identity provider
    (Microsoft Entra ID) is an open decision for the hand-over.

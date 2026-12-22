// GEIDA administration: confirm the actions that change people's access, and close the account menu.
(() => {
  const ASK = {
    make_admin: "Make the selected users administrators? They will be able to see and change everything.",
    deactivate: "Deactivate the selected users? They will be signed out and can't sign in until activated again.",
    make_user: "Remove the reviewer, staff and administrator roles from the selected users?",
    make_reviewer: "Change the role of the selected users to Reviewer?",
    make_shared: "Share the selected projects? Once published, every signed-in user can view them.",
    make_private: "Make the selected projects private? Only their owners, reviewers and administrators will see them.",
    send_reset: "Email a password reset link to the selected users?",
  };
  document.getElementById("changelist-form")?.addEventListener("submit", (e) => {
    const action = e.target.querySelector("select[name=action]")?.value;
    if (e.submitter?.name !== "index" || !ASK[action]) return;
    if (!e.target.querySelector("input.action-select:checked")) return;
    if (!confirm(ASK[action])) e.preventDefault();
  });
  const menu = document.querySelector(".account");
  if (menu) {
    document.addEventListener("click", (e) => { if (!menu.contains(e.target)) menu.open = false; });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") menu.open = false; });
  }
})();

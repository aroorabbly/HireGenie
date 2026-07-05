"""
confirmation.py — Shared confirm-before-finalize logic for shortlists.

Any SCREEN result that would be "finalized" (written to persistent storage or
triggering downstream actions) must pass through this confirmation gate.

- API: returns requires_confirmation=True, user must call POST /shortlist/confirm
- CLI: prompts y/n before writing finalized shortlist
"""
import logging
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# In-memory store of pending shortlists awaiting confirmation
# key: session_id, value: { candidate_ids, jd_id, proposed_at, ... }
_pending_shortlists: dict[str, dict] = {}
_finalized_shortlists: dict[str, dict] = {}


def store_pending_shortlist(
    session_id: str,
    candidate_ids: list[str],
    score_results: list[dict],
    jd_id: Optional[str] = None,
) -> str:
    """Store a proposed shortlist awaiting user confirmation. Returns session_id."""
    _pending_shortlists[session_id] = {
        "session_id": session_id,
        "candidate_ids": candidate_ids,
        "score_results": score_results,
        "jd_id": jd_id,
        "proposed_at": datetime.utcnow().isoformat(),
        "status": "pending",
    }
    logger.info(f"[CONFIRM] Pending shortlist stored: session_id={session_id}, {len(candidate_ids)} candidates")
    return session_id


def get_pending_shortlist(session_id: str) -> Optional[dict]:
    """Retrieve a pending shortlist by session ID."""
    return _pending_shortlists.get(session_id)


def confirm_shortlist(session_id: str, confirmed: bool) -> dict:
    """
    Finalize or reject a pending shortlist.

    confirmed=True: moves from pending to finalized store
    confirmed=False: removes from pending store (rejected)

    Returns status dict.
    """
    pending = _pending_shortlists.get(session_id)
    if not pending:
        return {
            "success": False,
            "message": f"No pending shortlist found for session_id='{session_id}'",
        }

    if confirmed:
        # Move to finalized store
        pending["status"] = "confirmed"
        pending["confirmed_at"] = datetime.utcnow().isoformat()
        _finalized_shortlists[session_id] = pending
        del _pending_shortlists[session_id]

        n = len(pending["candidate_ids"])
        logger.info(f"[CONFIRM] Shortlist CONFIRMED: session_id={session_id}, {n} candidates finalized")
        return {
            "success": True,
            "confirmed": True,
            "session_id": session_id,
            "message": f"Shortlist confirmed! {n} candidates have been finalized.",
            "finalized_candidates": pending["candidate_ids"],
        }
    else:
        # Rejected — remove from pending
        del _pending_shortlists[session_id]
        logger.info(f"[CONFIRM] Shortlist REJECTED: session_id={session_id}")
        return {
            "success": True,
            "confirmed": False,
            "session_id": session_id,
            "message": "Shortlist rejected. No candidates were finalized. You can run screening again.",
        }


def cli_confirm_shortlist(session_id: str, score_results: list[dict]) -> bool:
    """
    CLI-specific confirmation flow. Prints the proposed shortlist and prompts y/n.
    Returns True if confirmed, False if rejected.
    """
    print("\n" + "=" * 60)
    print("CONFIRM SHORTLIST — Review before finalizing")
    print("=" * 60)

    for i, result in enumerate(score_results, 1):
        print(f"\n  {i}. {result.get('candidate_name', 'Unknown')} — Score: {result.get('match_score', 0):.1f}/100")
        matched = result.get('matched_skills', [])
        missing = result.get('missing_skills', [])
        if matched:
            print(f"     ✓ Matched: {', '.join(matched[:4])}")
        if missing:
            print(f"     ✗ Missing: {', '.join(missing[:4])}")

    print(f"\nFinalize this shortlist of {len(score_results)} candidates?")
    while True:
        answer = input("  → Enter (y)es to confirm or (n)o to reject: ").strip().lower()
        if answer in ("y", "yes"):
            confirm_shortlist(session_id, confirmed=True)
            print("✅ Shortlist confirmed and saved.\n")
            return True
        elif answer in ("n", "no"):
            confirm_shortlist(session_id, confirmed=False)
            print("❌ Shortlist rejected. No action taken.\n")
            return False
        else:
            print("   Please enter 'y' or 'n'.")


def get_all_finalized_shortlists() -> list[dict]:
    """Return all confirmed shortlists."""
    return list(_finalized_shortlists.values())

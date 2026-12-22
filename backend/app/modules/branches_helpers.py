from app.modules.organizations.models import Branch


def branch_label(branch: Branch | None) -> str | None:
    if branch is None:
        return None
    parts = [branch.name]
    if branch.address:
        parts.append(branch.address)
    if branch.phone:
        parts.append(f"Ph: {branch.phone}")
    return " | ".join(parts)

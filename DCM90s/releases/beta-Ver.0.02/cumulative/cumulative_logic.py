# Called by the original install / check / undo transaction.
PATCH_NAME = 'DCM90s.BattleResultFix.dll'
PATCH_SHA = '7f40de15020fe88182277d40fe155675ebbd837c279add2767a71cd2361d0685'
PATCH_KEY = MOD + '/' + PATCH_NAME


def verify_receipt(assets):
    patch = target(assets, PATCH_KEY)
    return verify_beta001_receipt(assets) and patch.is_file() and sha(patch) == PATCH_SHA


def assemble(assets, scratch):
    payload = HERE / PATCH_NAME
    if not payload.is_file() or sha(payload) != PATCH_SHA:
        raise ValueError('베타 Ver.0.02 전투 결과 DLL이 손상되었습니다. 배포 ZIP을 다시 풀어 주세요.')
    changes, notes, expected = assemble_beta001(assets, scratch)
    destination = target(assets, PATCH_KEY)
    previous = sha(destination) if destination.is_file() else None
    if previous != PATCH_SHA:
        changes[PATCH_KEY] = payload
        expected[PATCH_KEY] = previous
    return changes, notes, expected

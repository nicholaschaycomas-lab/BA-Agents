"""Release signing for the BA AI Kit (maintainers and the release workflow only).

    python kit/tools/kit_signing.py new
        Makes a new release key. Prints the PUBLIC key, which goes in
        kit/src/update-key.txt (committed), and the PRIVATE key, which goes
        only in the repository secret KIT_SIGNING_KEY (Settings > Secrets and
        variables > Actions). Never commit or paste the private key anywhere else.

    python kit/tools/kit_signing.py sign <zip> <version>
        Run by .github/workflows/kit-release.yml with KIT_SIGNING_KEY in the
        environment. Writes <zip>.sig, which installed kits check before updating.

Once kit/src/update-key.txt exists, installed kits refuse any update that
isn't signed with the matching private key, so a stolen GitHub token alone
can't push code to every BA's PC.
"""
from __future__ import annotations

import hashlib
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from aitools import ed25519  # noqa: E402


def main(argv: list[str]) -> None:
    if argv[:1] == ["new"]:
        sk = secrets.token_bytes(32)
        print("PUBLIC key (put this line in kit/src/update-key.txt):")
        print(ed25519.public_key(sk).hex())
        print("\nPRIVATE key (put this only in the KIT_SIGNING_KEY repository secret):")
        print(sk.hex())
    elif argv[:1] == ["sign"] and len(argv) == 3:
        key = os.environ.get("KIT_SIGNING_KEY", "").strip()
        if not key:
            raise SystemExit("KIT_SIGNING_KEY is not set")
        sk = bytes.fromhex(key)
        zpath, version = Path(argv[1]), argv[2]
        digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
        sig = ed25519.sign(sk, ed25519.signed_message(version, digest))
        pub_file = Path(__file__).resolve().parents[1] / "src" / "update-key.txt"
        if pub_file.exists():
            pub = "".join(ln.strip() for ln in pub_file.read_text(encoding="utf-8").splitlines()
                          if ln.strip() and not ln.startswith("#"))
            if ed25519.public_key(sk).hex() != pub:
                raise SystemExit("KIT_SIGNING_KEY does not match kit/src/update-key.txt")
        if not ed25519.verify(ed25519.public_key(sk), ed25519.signed_message(version, digest), sig):
            raise SystemExit("signature check failed")
        Path(str(zpath) + ".sig").write_text(sig.hex() + "\n", encoding="ascii")
        print(f"signed {zpath.name}")
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    main(sys.argv[1:])

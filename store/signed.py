# Checks that the app list really came from this store. The firmware doesn't
# check who it's talking to over HTTPS, so the list is signed when it's built and
# checked here. It has the SHA-256 of every file, so that covers the apps too.
#
# The signature is RSA PKCS #1 v1.5 with SHA-256 (RFC 8017, section 8.2.2).

import hashlib

# The public half of the store's key. build.py checks that it matches.
E = 65537
N = int(
    "bf30a65ffa77d9f490934f221db99882d2f8fc34a0b3180f182f8b37d07f4fd8"
    "eed63a154b81b5244997c5517ea8ac4bfae6ba010e32d849c806627bfefe6632"
    "73b654d721fc09a369418da1802d0e96d229e990cff15b40cd0d869d90dfb7d8"
    "79a776c53d0e28058f005e695497d46242849f3f28708192c8896fe628cb39dd"
    "c7562265e742a36fb7333ec6f8c6acea5ed9b7c4dd48ad2d90bd00075b83d735"
    "d8160d2bb01989d71507a201bc87a27e90357e869e253e67de114343ae427966"
    "7f09d3ceba366c48becacafde08476c965c980d850fc0b021e710e486bef35a7"
    "6d87fa1e8f888f8b7975ac2016df5914c00746bc0432c81ccb12d49be290fa3a"
    "55b1b7181513de7c79a06182ef5d71a6238aa0e91a93f5da823873c2b57666a0"
    "d6c5efbac2982a8465fbad316ef4536780e8d59e020552f5fd8247d281bb3ac6"
    "dea1765a79828ad23b75a4d0f1c56cccdb193a5aca6b870c133b60744403ccda"
    "52446be5a3e14abc9a51b83eee1e244fc0e03eb05abdcfe8a8993d3bff848b37", 16)
SIZE = 384  # bytes in N, and in a signature

OLDEST = 1  # never accept a list with a lower serial than this

# What comes before the hash in a SHA-256 signature
PREFIX = b"\x30\x31\x30\x0d\x06\x09\x60\x86\x48\x01\x65\x03\x04\x02\x01\x05\x00\x04\x20"


def verify(message, signature, n=N, size=SIZE):
    if len(signature) != size:
        return False
    s = int.from_bytes(signature, "big")
    if s >= n:
        return False
    # Make the one right answer and compare all of it, rather than picking
    # through what we were sent
    tail = b"\x00" + PREFIX + hashlib.sha256(message).digest()
    wanted = b"\x00\x01" + b"\xff" * (size - 2 - len(tail)) + tail
    return pow(s, E, n).to_bytes(size, "big") == wanted

"""Unit tests for framework primitives that don't need a project."""

from sfsec.canonical import canonical_json, hash_obj, sha256_hex
from sfsec.globmatch import any_glob_match, glob_match


def test_canonical_json_is_stable():
    a = {"b": 1, "a": 2, "c": [3, 2, 1]}
    b = {"c": [3, 2, 1], "a": 2, "b": 1}
    assert canonical_json(a) == canonical_json(b)
    assert hash_obj(a) == hash_obj(b)


def test_sha256_known_vector():
    assert sha256_hex("") == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


def test_glob_double_star_matches_nested():
    assert glob_match("src/**/*.sol", "src/Vault.sol")
    assert glob_match("src/**/*.sol", "src/a/b/Deep.sol")
    assert not glob_match("src/**/*.sol", "test/Vault.sol")


def test_glob_single_star_stays_in_segment():
    assert glob_match("test/exploits/*.sol", "test/exploits/Reentrancy.sol")
    assert not glob_match("test/exploits/*.sol", "test/exploits/sub/Deep.sol")


def test_glob_star_prefix():
    assert glob_match("test/exploits/*Reentrancy*", "test/exploits/MyReentrancyAttack")
    assert any_glob_match(["a/*.sol", "b/**"], "b/c/d.txt")

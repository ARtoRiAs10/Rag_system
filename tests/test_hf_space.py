"""Guard tests for the Hugging Face Spaces bundle."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_root_dockerfile_is_all_in_one():
    text = open(os.path.join(ROOT, "Dockerfile")).read()
    assert "all-in-one" in text or "entrypoint.sh" in text
    assert "7860" in text  # HF Spaces default app port


def test_hf_space_readme_frontmatter():
    text = open(os.path.join(ROOT, "deploy", "huggingface", "README.md")).read()
    assert text.startswith("---")
    for needle in ("sdk: docker", "app_port: 7860", "license: gpl-3.0"):
        assert needle in text, needle


def test_hf_dockerfile_matches_allinone():
    a = open(os.path.join(ROOT, "Dockerfile.allinone")).read()
    b = open(os.path.join(ROOT, "deploy", "huggingface", "Dockerfile")).read()
    assert a == b

"""purge_and_block の純粋関数テスト"""

import pytest

from purge_and_block import build_query, load_domains


class TestBuildQuery:
    def test_single_domain(self):
        assert build_query(["example.com"]) == "(from:@example.com)"

    def test_multiple_domains(self):
        result = build_query(["a.com", "b.com", "c.com"])
        assert result == "(from:@a.com OR from:@b.com OR from:@c.com)"

    def test_empty_list(self):
        # 空でも例外は出ない（呼び出し側で件数チェックする想定）
        assert build_query([]) == "()"

    def test_preserves_order(self):
        domains = ["z.com", "a.com", "m.com"]
        result = build_query(domains)
        assert result == "(from:@z.com OR from:@a.com OR from:@m.com)"


class TestLoadDomains:
    def test_basic(self, tmp_path):
        cfg = tmp_path / "c.yaml"
        cfg.write_text("block_domains:\n  - foo.com\n  - bar.com\n")
        assert load_domains(cfg) == ["foo.com", "bar.com"]

    def test_strips_whitespace(self, tmp_path):
        cfg = tmp_path / "c.yaml"
        cfg.write_text("block_domains:\n  - '  foo.com  '\n")
        assert load_domains(cfg) == ["foo.com"]

    def test_skips_empty_and_non_string(self, tmp_path):
        cfg = tmp_path / "c.yaml"
        cfg.write_text("block_domains:\n  - foo.com\n  - ''\n  - null\n  - bar.com\n")
        assert load_domains(cfg) == ["foo.com", "bar.com"]

    def test_missing_key_returns_empty(self, tmp_path):
        cfg = tmp_path / "c.yaml"
        cfg.write_text("other_key: 1\n")
        assert load_domains(cfg) == []

    def test_empty_file_returns_empty(self, tmp_path):
        cfg = tmp_path / "c.yaml"
        cfg.write_text("")
        assert load_domains(cfg) == []

    def test_invalid_type_raises(self, tmp_path):
        cfg = tmp_path / "c.yaml"
        cfg.write_text("block_domains: not-a-list\n")
        with pytest.raises(ValueError, match="must be a list"):
            load_domains(cfg)

    def test_with_comments(self, tmp_path):
        cfg = tmp_path / "c.yaml"
        cfg.write_text(
            "# header comment\n"
            "block_domains:\n"
            "  # inline\n"
            "  - foo.com\n"
            "  - bar.com  # trailing\n"
        )
        assert load_domains(cfg) == ["foo.com", "bar.com"]

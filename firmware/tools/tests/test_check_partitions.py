"""Unit tests for check-partitions.py (good and bad samples of both inputs)."""
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("check_partitions", os.path.join(HERE, "..", "check-partitions.py"))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

GOOD_CSV = """# comment
bootloader,,68K,code,TRUE,FALSE
app,,1836K,code,TRUE,FALSE
app1,,476K,code,TRUE,FALSE
download,,1564K,data,TRUE,
usr_config,,144K,data,TRUE,
rf_firmware,0x3FE000,4K,data,TRUE,
net_param,0x3FF000,4K,data,TRUE,
"""
# Same shape as the SDK's generated vnd_flash_new.c.
VND_FMT = "    [BK_PARTITION_%s_USER] = \n    {\n        .partition_start_addr = 0x%x,\n        .partition_length = 0x%x,\n    },\n"
GOOD_VND = "const bk_logic_partition_t bk_flash_partitions[BK_PARTITION_MAX_USER] = {\n" + "".join(VND_FMT % (e, s, l) for e, s, l in cp.SPEC_TABLE.values())


class CheckPartitions(unittest.TestCase):
    def test_good_sample_passes(self):
        self.assertEqual(cp.check(cp.parse_csv(GOOD_CSV), cp.parse_vnd(GOOD_VND)), [])

    def test_repo_csv_is_good(self):
        path = os.path.join(HERE, "..", "..", "app", "common", "partitions.csv")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(cp.check(cp.parse_csv(f.read()), cp.parse_vnd(GOOD_VND)), [])

    def test_easyflash_split_fails(self):
        bad = GOOD_CSV.replace("usr_config,,144K", "usr_config,,136K") + "easyflash,,8K,data,TRUE,\n"
        probs = cp.check(cp.parse_csv(bad), cp.parse_vnd(GOOD_VND))
        self.assertTrue(any("easyflash" in p for p in probs))
        self.assertTrue(any("usr_config" in p for p in probs))

    def test_wrong_offset_fails(self):
        bad = GOOD_VND.replace("0x253000", "0x254000")
        self.assertTrue(cp.check(cp.parse_csv(GOOD_CSV), cp.parse_vnd(bad)))

    def test_missing_partition_fails(self):
        bad = "".join(VND_FMT % (e, s, l) for e, s, l in list(cp.SPEC_TABLE.values())[:-1])
        self.assertTrue(cp.check(cp.parse_csv(GOOD_CSV), cp.parse_vnd(bad)))

    def test_extra_vnd_partition_fails(self):
        bad = GOOD_VND + VND_FMT % ("EASYFLASH", 0x3FC000, 0x2000)
        self.assertTrue(any("extra" in p for p in cp.check(cp.parse_csv(GOOD_CSV), cp.parse_vnd(bad))))


if __name__ == "__main__":
    unittest.main()

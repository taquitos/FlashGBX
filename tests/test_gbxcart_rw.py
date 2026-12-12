import unittest
from unittest.mock import Mock

from FlashGBX.hw_GBxCartRW import GBxCartSerial, GbxDevice


class GBxCartRWCompatibilityTests(unittest.TestCase):
	def setUp(self):
		self.device = GbxDevice()
		self.device.FW = {
			"pcb_ver": 4,
			"cfw_id": "L",
			"fw_ver": 1,
			"fw_ts": 1709317610,
		}

	def test_v13_accepts_bundled_l1_and_clears_stale_status(self):
		self.device.FW_UPDATE_REQ = 2
		self.assertFalse(self.device.FirmwareUpdateAvailable())
		self.assertIs(self.device.FW_UPDATE_REQ, False)
		self.assertEqual(self.device.GetSupportedModes(), ["DMG", "AGB"])

	def test_v13_requires_matching_firmware(self):
		for changes in (
			{"cfw_id": "", "fw_ver": 0, "fw_ts": 0},
			{"fw_ts": 1709317609},
			{"cfw_id": "X"},
			{"fw_ver": 16},
		):
			with self.subTest(changes=changes):
				firmware = self.device.FW.copy()
				self.device.FW.update(changes)
				self.assertTrue(self.device.FirmwareUpdateAvailable())
				self.assertIs(self.device.FW_UPDATE_REQ, True)
				self.device.FW = firmware

	def test_v13_does_not_send_modern_commands(self):
		serial = self.device.DEVICE = Mock(spec=GBxCartSerial)
		serial.is_open = True
		self.device.SetFlowControl(True)
		self.device.ChangeBaudRate(1500000)
		self.assertFalse(self.device.SupportsBaudRateChange())
		self.assertFalse(self.device.CanPowerCycleCart())
		self.assertFalse(self.device.IsClkConnected())
		self.assertFalse(self.device.SupportsBootloaderReset())
		self.assertIsNone(self.device.ReadDeviceSerial())
		self.assertEqual(self.device.GetBaudRate(), 1000000)
		serial.ConfigureACK.assert_not_called()
		serial.write.assert_not_called()

	def test_discontinued_boards_stay_discontinued(self):
		for pcb in (2, 90, 100, 101):
			with self.subTest(pcb=pcb):
				self.device.FW.update(pcb_ver=pcb, fw_ver=0)
				self.assertTrue(self.device.FirmwareUpdateAvailable())
				self.assertEqual(self.device.FW_UPDATE_REQ, 2)

	def test_v14_retains_optional_update_and_transport_checks(self):
		for pcb in (5, 6):
			with self.subTest(pcb=pcb):
				self.device.FW.update(pcb_ver=pcb, fw_ver=16,
					fw_ts=self.device.DEVICE_LATEST_FW_TS[pcb], uart_ack=True, uart_rle=True)
				self.assertTrue(self.device.SupportsBaudRateChange())
				self.assertFalse(self.device.FirmwareUpdateAvailable())
				self.device.FW["uart_ack"] = False
				self.assertTrue(self.device.FirmwareUpdateAvailable())
				self.assertIs(self.device.FW_UPDATE_REQ, False)

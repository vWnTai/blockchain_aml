"""Local EVM regression tests for AMLCore.sol (never connects to a live network).

Optional test tools: web3, eth-tester[py-evm], and solc 0.8.20.
Set AML_SOLC_PATH to the compiler executable. AML_TEST_DEPS can point to an
isolated pip --target directory. Tests skip when those tools are unavailable.
Run: python -X utf8 -m unittest test_solidity_aml -v
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

if os.environ.get('AML_TEST_DEPS'):
    sys.path.insert(0, os.environ['AML_TEST_DEPS'])

try:
    from eth_tester import EthereumTester, PyEVMBackend
    from eth_tester.exceptions import TransactionFailed
    from web3 import Web3, EthereumTesterProvider
    TOOLS_AVAILABLE = True
except ImportError:
    TOOLS_AVAILABLE = False

COMPILER = os.environ.get('AML_SOLC_PATH') or shutil.which('solc')
SOURCE = Path(__file__).resolve().with_name('AMLCore.sol')


@unittest.skipUnless(TOOLS_AVAILABLE and COMPILER, 'Requires local solc, web3 and eth-tester[py-evm]')
class SolidityAMLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compilations = {}
        for optimized in (False, True):
            payload = {
                'language': 'Solidity',
                'sources': {'AMLCore.sol': {'content': SOURCE.read_text(encoding='utf-8')}},
                'settings': {'optimizer': {'enabled': optimized, 'runs': 200},
                             'outputSelection': {'*': {'*': ['abi', 'evm.bytecode.object',
                                                            'evm.deployedBytecode.object']}}},
            }
            result = subprocess.run([COMPILER, '--standard-json'], input=json.dumps(payload),
                                    text=True, capture_output=True, check=True)
            data = json.loads(result.stdout)
            errors = [entry['formattedMessage'] for entry in data.get('errors', [])
                      if entry['severity'] == 'error']
            if errors:
                raise AssertionError('\n'.join(errors))
            cls.compilations[optimized] = data['contracts']['AMLCore.sol']['AMLCore']

    def setUp(self):
        self.web3 = Web3(EthereumTesterProvider(EthereumTester(PyEVMBackend())))
        self.accounts = self.web3.eth.accounts
        self.deploy()

    def deploy(self):
        compiled = self.compilations[True]
        factory = self.web3.eth.contract(abi=compiled['abi'], bytecode=compiled['evm']['bytecode']['object'])
        receipt = self.web3.eth.wait_for_transaction_receipt(
            factory.constructor().transact({'from': self.accounts[0], 'gas': 12000000}))
        self.assertEqual(receipt.status, 1)
        self.core = self.web3.eth.contract(address=receipt.contractAddress, abi=compiled['abi'])
        for address in self.accounts[:6]:
            self.transact(self.core.functions.taoVi(address))
            self.transact(self.core.functions.capCoin(address, 1000000))

    def transact(self, function, sender=0, gas=12000000):
        receipt = self.web3.eth.wait_for_transaction_receipt(
            function.transact({'from': self.accounts[sender], 'gas': gas}))
        self.assertEqual(receipt.status, 1)
        return receipt

    def send(self, sender, receiver, amount):
        receipt = self.transact(self.core.functions.chuyenTien(self.accounts[receiver], amount * 100), sender)
        tx_id = self.core.functions.soLuongGiaoDich().call()
        return self.core.functions.phanTich(tx_id).call(), receipt

    def codes(self, assessment):
        return {reason[0]: reason[1] for reason in assessment[2]}

    def watch(self, index):
        self.transact(self.core.functions.doiTheoDoi(self.accounts[index]))

    def sync(self, batch=100):
        while self.core.functions.daDongBoLanTruyen().call() < self.core.functions.soLuongGiaoDich().call():
            self.transact(self.core.functions.capNhatLanTruyen(batch), sender=5)

    def state(self):
        return (self.core.functions.thoiGian().call(),
                self.core.functions.soLuongGiaoDich().call(), self.core.functions.soLuongSAR().call(),
                self.core.functions.daDongBoLanTruyen().call(),
                [self.core.functions.soDu(a).call() for a in self.accounts[:6]])

    def test_compilation_size_with_and_without_optimizer(self):
        sizes = {str(optimized): len(compiled['evm']['deployedBytecode']['object']) // 2
                 for optimized, compiled in self.compilations.items()}
        for size in sizes.values():
            self.assertLessEqual(size, 24576)
        print('Solidity runtime bytes:', sizes)

    def test_all_eight_original_rules_and_weights(self):
        scenarios = [
            ('VI_THEO_DOI', 60, [(0, 1, 10)], True),
            ('LAN_TRUYEN_RUI_RO', 40, [(0, 1, 100), (1, 2, 90)], True),
            ('LAN_TRUYEN_RUI_RO', 20, [(0, 1, 100), (1, 2, 90), (2, 3, 80)], True),
            ('GIA_TRI_LON', 30, [(0, 1, 1000)], False),
            ('CHIA_NHO', 35, [(0, 1, 400)] * 3, False),
            ('PHAN_TAN', 20, [(0, 1, 10), (0, 2, 10), (0, 3, 10)], False),
            ('TAN_SUAT', 20, [(0, 1, 10)] * 5, False),
            ('CHUYEN_TIEP_NHANH', 35, [(0, 1, 100), (1, 2, 90)], False),
            ('VONG_TRON', 35, [(0, 1, 100), (1, 2, 90), (2, 0, 80)], False),
        ]
        for rule, points, transfers, watched in scenarios:
            with self.subTest(rule=rule, points=points):
                self.deploy()
                if watched:
                    self.watch(0)
                for transfer in transfers:
                    assessment, _ = self.send(*transfer)
                self.assertEqual(self.codes(assessment)[rule], points)
                self.assertTrue(self.core.functions.kiemTraChuoi().call()[0])

    def test_watchlist_change_preserves_all_historical_results_and_sar(self):
        original, _ = self.send(0, 1, 10)
        self.assertEqual(original[0], 0)
        version = self.core.functions.layPhienDanhGia(1).call()
        self.watch(0)
        self.sync(batch=1)
        self.assertEqual(self.core.functions.phanTich(1).call(), original)
        self.assertEqual(self.core.functions.layPhienDanhGia(1).call(), version)
        self.assertEqual(self.core.functions.soLuongSAR().call(), 0)
        assessed, _ = self.send(0, 1, 10)
        self.assertEqual(self.codes(assessed)['VI_THEO_DOI'], 60)
        saved_report = self.core.functions.baoCaoSAR(0).call()
        saved_reasons = self.core.functions.layLyDoSAR(1).call()
        self.watch(0)
        self.sync()
        for _ in range(3):
            self.assertEqual(self.core.functions.phanTich(2).call(), assessed)
        self.assertEqual(self.core.functions.baoCaoSAR(0).call(), saved_report)
        self.assertEqual(self.core.functions.layLyDoSAR(1).call(), saved_reasons)
        self.assertEqual(self.core.functions.soLuongSAR().call(), 1)

    def test_replay_is_batched_permissionless_and_preserves_state(self):
        self.send(0, 1, 100)
        self.send(1, 2, 90)
        self.watch(0)
        before = self.state()
        with self.assertRaises(TransactionFailed):
            self.core.functions.chuyenTien(self.accounts[3], 100).call({'from': self.accounts[2]})
        for invalid in (0, 101):
            with self.assertRaises(TransactionFailed):
                self.core.functions.capNhatLanTruyen(invalid).call()
        self.transact(self.core.functions.capNhatLanTruyen(1), sender=5)
        self.assertEqual(self.core.functions.daDongBoLanTruyen().call(), 1)
        self.transact(self.core.functions.capNhatLanTruyen(100), sender=4)
        self.assertEqual(self.core.functions.daDongBoLanTruyen().call(), 2)
        after = self.state()
        self.assertEqual(before[:3], after[:3])
        self.assertEqual(before[4], after[4])
        assessment, _ = self.send(2, 3, 80)
        self.assertEqual(self.codes(assessment)['LAN_TRUYEN_RUI_RO'], 20)
        self.transact(self.core.functions.capNhatLanTruyen(100), sender=5)
        self.assertEqual(self.core.functions.daDongBoLanTruyen().call(), 3)

    def test_replay_uses_temporal_order_not_future_edges(self):
        self.send(1, 2, 90)
        self.send(0, 1, 100)
        self.watch(0)
        self.sync(batch=1)
        assessed, _ = self.send(2, 3, 80)
        self.assertNotIn('LAN_TRUYEN_RUI_RO', self.codes(assessed))

    def test_removed_watchlist_does_not_leave_stale_taint(self):
        self.watch(0)
        self.send(0, 1, 100)
        self.send(1, 2, 90)
        self.watch(0)
        self.sync(batch=1)
        assessed, _ = self.send(2, 3, 80)
        self.assertNotIn('LAN_TRUYEN_RUI_RO', self.codes(assessed))

    def test_watchlist_change_during_replay_restarts_version(self):
        self.send(0, 1, 100)
        self.send(1, 2, 90)
        self.watch(0)
        self.transact(self.core.functions.capNhatLanTruyen(1))
        self.watch(0)
        self.assertEqual(self.core.functions.daDongBoLanTruyen().call(), 0)
        self.sync(batch=1)
        assessed, _ = self.send(2, 3, 80)
        self.assertNotIn('LAN_TRUYEN_RUI_RO', self.codes(assessed))

    def test_time_window_includes_60_and_excludes_61(self):
        for elapsed, expected in ((60, True), (61, False)):
            with self.subTest(elapsed=elapsed):
                self.deploy()
                self.send(0, 1, 100)
                self.transact(self.core.functions.tangThoiGian(elapsed - 10))
                assessed, _ = self.send(1, 2, 80)
                self.assertEqual('CHUYEN_TIEP_NHANH' in self.codes(assessed), expected)

    def test_gas_does_not_grow_with_total_history(self):
        self.watch(5)  # An unrelated watched wallet still exercises taint lookup.
        gas = {}
        for count in range(1, 161):
            _, receipt = self.send(0, 1, 1)
            if count in (20, 80, 160):
                gas[count] = receipt.gasUsed
        self.assertLessEqual(gas[160], gas[20] + 15000)
        print('Transfer gas with watched wallet and history sizes:', gas)
        self.watch(0)
        self.transact(self.core.functions.capNhatLanTruyen(100), sender=5)
        self.assertEqual(self.core.functions.daDongBoLanTruyen().call(), 100)
        self.transact(self.core.functions.capNhatLanTruyen(100), sender=5)
        self.assertEqual(self.core.functions.daDongBoLanTruyen().call(), 160)

    def test_authorization_freeze_and_rejection_are_atomic(self):
        with self.assertRaises(TransactionFailed):
            self.core.functions.doiTheoDoi(self.accounts[0]).call({'from': self.accounts[1]})
        with self.assertRaises(TransactionFailed):
            self.core.functions.capCoin(self.accounts[1], 100).call({'from': self.accounts[1]})
        self.transact(self.core.functions.doiDongBang(self.accounts[1]))
        before = self.state()
        for sender, receiver in ((0, 1), (1, 0)):
            with self.assertRaises(TransactionFailed):
                self.core.functions.chuyenTien(self.accounts[receiver], 100).call({'from': self.accounts[sender]})
        self.assertEqual(before, self.state())
        self.transact(self.core.functions.doiDongBang(self.accounts[1]))
        receipt = self.web3.eth.wait_for_transaction_receipt(
            self.core.functions.chuyenTien(self.accounts[1], 100).transact(
                {'from': self.accounts[0], 'gas': 50000}))
        self.assertEqual(receipt.status, 0)
        self.assertEqual(before, self.state())
        with self.assertRaises(TransactionFailed):
            self.core.functions.phanTich(1).call()

    def test_score_cap_sar_and_chain_verification(self):
        self.watch(1)
        self.send(0, 1, 2000)
        assessed, _ = self.send(1, 0, 1600)
        self.assertEqual(assessed[0], 100)
        self.assertEqual(assessed[1], 2)
        self.assertEqual(self.core.functions.soLuongSAR().call(), 2)
        self.assertTrue(self.core.functions.kiemTraChuoi().call()[0])
        self.assertEqual(self.core.functions.tongCung().call(),
                         sum(self.core.functions.soDu(a).call() for a in self.accounts[:6]))


if __name__ == '__main__':
    unittest.main()

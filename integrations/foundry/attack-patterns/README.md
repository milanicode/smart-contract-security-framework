# Attack-pattern exploit-test skeletons

Original Foundry test **skeletons** for adversarial review. Patterned on
DeFiHackLabs PoC structure (arrange → attack → assert profit/failure) but
**not** a vendored copy of that repository.

## How to use

1. During `@50-adversarial-review`, pick skeletons matching enabled feature
   flags / threat-model capabilities.
2. Copy into the target project as `test/exploits/<Name>.t.sol`.
3. Replace `TARGET`-style placeholders with the real protocol contracts.
4. Make the strongest attack you can. Prefer asserting the attack **fails**
   on fixed code (regression). If it succeeds, you have a finding.
5. Record attempts via `security-check <ID> --analysis ...`.

## Library

| File | Family | Related checks |
|------|--------|----------------|
| `ReentrancyClassic.t.sol` | Classic CEI break | SEC-REENT-* |
| `ReentrancyCrossFunction.t.sol` | Cross-function reentrancy | SEC-REENT-002 |
| `Erc4626Donation.t.sol` | Donation / inflation | SEC-MATH-003, SEC-TOKEN-003 |
| `OracleSpotManipulation.t.sol` | Spot/TWAP oracle | SEC-ORACLE-002, SEC-FLASH-003 |
| `FlashLoanCallback.t.sol` | Flash callback auth | SEC-FLASH-001 |
| `GovernanceTakeover.t.sol` | Flash vote / takeover | SEC-GOV-002 |
| `Eip7702DelegatedClaim.t.sol` | EIP-7702 delegated drain | SEC-DELEG-* |
| `FakeCallback.t.sol` | Spoofed token/lender hooks | SEC-EXT-006, SEC-TOKEN-005 |
| `ArbitraryCallForwarding.t.sol` | Open calldata forward | SEC-INPUT-001/002 |
| `PrecisionLoss.t.sol` | Rounding cycles | SEC-MATH-005 |
| `AccessControlMissing.t.sol` | Missing ACL | SEC-ACCESS-009 |
| `BusinessLogic.t.sol` | Spec divergence / claim replay | SEC-LOGIC-006 |
| `SignatureReplay.t.sol` | Sig replay / permit | SEC-SIG-* |

Licensing: original skeletons under the repository MIT license. Incident URLs
in comments are references only.

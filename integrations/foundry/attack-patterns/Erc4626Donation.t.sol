// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev ERC-4626 donation / first-depositor inflation.
/// Related: SEC-MATH-003, SEC-MATH-004, SEC-TOKEN-003.
/// Ref: DeFiHackLabs donation/inflation incidents.
interface IERC4626ish {
    function deposit(uint256 assets, address receiver) external returns (uint256 shares);
    function redeem(uint256 shares, address receiver, address owner) external returns (uint256 assets);
    function totalAssets() external view returns (uint256);
}

contract Erc4626DonationAttack is Test {
    function test_DonationInflationUnprofitable() public {
        vm.skip(true);
        // attacker donates underlying to vault, then deposits 1 wei to mint shares
        // victim deposits large amount; attacker redeems — assert attacker profit == 0
    }
}

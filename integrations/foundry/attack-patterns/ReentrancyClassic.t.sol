// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Skeleton: classic eth-reentrancy on withdraw (CEI violation).
/// Related: SEC-REENT-001, SEC-REENT-006. Ref: DeFiHackLabs reentrancy family.
interface IVaultish {
    function deposit() external payable;
    function withdraw() external;
}

contract ReentrancyClassicAttack is Test {
    IVaultish internal victim;
    Attack internal attack;

    function setUp() public {
        // victim = IVaultish(address(new YourVault()));
        // attack = new Attack(victim);
        // vm.deal(address(attack), 1 ether);
    }

    function test_AttackReentrancyFailsOnFixedCode() public {
        vm.skip(true); // remove when wired
        // attack.seedAndAttack{value: 1 ether}();
        // assertEq(address(victim).balance, /* expected remaining */);
    }
}

contract Attack {
    IVaultish immutable victim;
    uint256 public calls;

    constructor(IVaultish v) {
        victim = v;
    }

    function seedAndAttack() external payable {
        victim.deposit{value: msg.value}();
        victim.withdraw();
    }

    receive() external payable {
        if (calls++ < 3 && address(victim).balance > 0) {
            victim.withdraw();
        }
    }
}

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_asic1a_iq_magnitude(dut):

    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0

    clock = Clock(dut.clk, 100, unit="ns")
    cocotb.start_soon(clock.start())

    await ClockCycles(dut.clk, 3)
    await Timer(2, unit="ns")

    assert int(dut.uo_out.value) == 0
    assert int(dut.uio_oe.value) == 0
    assert int(dut.uio_out.value) == 0

    dut.rst_n.value = 1

    async def cycle(data=0, command=0):
        await FallingEdge(dut.clk)
        dut.ui_in.value = data & 255
        dut.uio_in.value = command
        await RisingEdge(dut.clk)
        await Timer(2, unit="ns")

    async def read_power():
        dut.uio_in.value = 0
        await Timer(2, unit="ns")
        lo = int(dut.uo_out.value)

        dut.uio_in.value = 8
        await Timer(2, unit="ns")
        hi = int(dut.uo_out.value)

        assert int(dut.uio_oe.value) == 0
        assert int(dut.uio_out.value) == 0

        return lo | (hi << 8)

    async def calculate(i, q):
        await cycle(i, 1)
        await cycle(q, 2)
        await cycle(0, 4)

        expected = i * i + q * q
        actual = await read_power()

        assert actual == expected, (
            f"I={i} Q={q} "
            f"expected={expected:#06x} "
            f"actual={actual:#06x}"
        )

        return expected

    vectors = [
        (0, 0),
        (1, 1),
        (3, -4),
        (-1, -1),
        (127, 127),
        (-128, -128),
        (-128, 127),
        (127, -128),
        (0, -128),
        (-128, 0),
        (0, 127),
        (127, 0),
    ]

    rng = random.Random(0xA51C)

    for _ in range(64):
        vectors.append((
            rng.randint(-128, 127),
            rng.randint(-128, 127),
        ))

    for i, q in vectors:
        await calculate(i, q)

    # Invalid simultaneous commands must not update
    # the I, Q, or power registers.

    expected = await calculate(7, -9)

    for command in (3, 5, 6, 7):
        await cycle(0x55, command)
        assert await read_power() == expected

        await cycle(0, 4)
        assert await read_power() == expected

    # Verify the active-low reset is synchronous.

    await FallingEdge(dut.clk)
    dut.rst_n.value = 0
    await Timer(2, unit="ns")

    assert await read_power() == expected

    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")

    assert await read_power() == 0

    dut._log.info(
        "ASIC1A_COCOTB_FUNCTIONAL_PASS vectors=%d",
        len(vectors),
    )

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library DEBUG_LIB;

entity wrapper_uart_debug_tb is
    generic(
        G_GAP_MSG_DIV : integer := 10_000_000
    ); 
    port(
        clk : in std_logic;
        rst : in std_logic;

        txd : out std_logic
    );
end wrapper_uart_debug_tb;

architecture rtl of wrapper_uart_debug_tb is 
begin 
    i_uart_debug_top : entity DEBUG_LIB.uart_debug_top
    generic map(
        GC_BAUDRATE     => 115200,
        GC_CLK_FREQ     => 100_000_000,
        G_DEBUG_WIDTH   => 32,
        G_N_MSG         => 3,
        G_GAP_MSG_DIV   => G_GAP_MSG_DIV
    )
    port map(
        clk => clk,
        rst => rst,

        data_reg(0) => (7 downto 0 => '0') & X"FACADE",
        data_reg(1) => X"AAAAAAAA",
        data_reg(2) => X"BBBBBBBB",

        
        txd      => txd 
    );
end rtl;

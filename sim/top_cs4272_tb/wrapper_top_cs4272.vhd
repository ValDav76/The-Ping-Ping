library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library system_timer_lib;

library I2C_LIB;
use I2C_LIB.I2C_pkg.all;

library CS4272_LIB; 

entity wrapper_top_cs4272 is
    port (
        -- Clock / reset
        clk : in std_logic;
        rst : in std_logic;

        err_init    : out std_logic;
        done_init   : out std_logic; 

        CS_RSTN     : out std_logic;
        MCLK        : in std_logic; -- Master clock
        LRCK        : out std_logic; -- Left Right clock
        SCLK        : out std_logic; -- serial data clock
        CS_SDIN     : out std_logic; 
        CS_SDOUT    : in std_logic;

        -- I2C slave model interface
        sda_bus      : out std_logic;
        scl_bus      : out std_logic;
        sda_slave_o  : in std_logic;
        scl_slave_o  : in std_logic
    );
end entity;

architecture sim of wrapper_top_cs4272 is

    signal sda_pad_i    : std_logic;
    signal scl_pad_i    : std_logic;

    signal sda_pad_o    : std_logic;
    signal scl_pad_o    : std_logic;

    signal sda_padoen_o : std_logic;
    signal scl_padoen_o : std_logic;

    signal s_time_now_us : unsigned(63 downto 0);

begin

    -- Open-drain bus resolution

    sda_pad_i <= '0' when
        (sda_padoen_o = '0' or sda_slave_o = '0')
        else '1';

    scl_pad_i <= '0' when
        (scl_padoen_o = '0' or scl_slave_o = '0')
        else '1';

    sda_bus <= sda_pad_i;
    scl_bus <= scl_pad_i;

    -- DUT

    i_system_timer : entity system_timer_lib.system_timer
    port map(
        
        clk_100MHz      => clk,
        rst             => rst,
        time_now_raw    => open,
        time_now_us     => s_time_now_us
    );
    

    dut : entity CS4272_LIB.top_cs4272
    port map (
        clk => clk,
        rst => rst,
        rst_12m288 => rst,
        time_now_us => std_logic_vector(s_time_now_us),
        err_init    => err_init,
        done_init   => done_init, 
        scl_i       => scl_pad_i,
        scl_o       => scl_pad_o,
        scl_oe      => scl_padoen_o,
        sda_i       => sda_pad_i,
        sda_o       => sda_pad_o,
        sda_oe      => sda_padoen_o,
        CS_RSTN     => CS_RSTN,
        MCLK        => MCLK,
        LRCK        => LRCK,
        SCLK        => SCLK,
        CS_SDIN     => CS_SDIN,
        CS_SDOUT    => CS_SDOUT
    );

end architecture;
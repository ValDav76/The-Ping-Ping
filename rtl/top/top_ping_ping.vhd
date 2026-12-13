library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library CLK_LIB;
library CS4272_LIB;
library system_timer_lib;

library DEBUG_LIB;
use DEBUG_LIB.debug_pkg.all; 



entity top_ping_ping is
    generic(
        G_SIM           : boolean := false;
        G_CAP_MSG_DEBUG : integer := 10_000
    ); 
    port(
        clk_12mhz   : in std_logic;
        arst      : in std_logic; 

        sda         : inout std_logic;
        scl         : inout std_logic;

        -- I2S

        I2S_MCLK    : out std_logic; 
        I2S_LRCK    : out std_logic; 
        I2S_SCLK    : out std_logic;

        I2S_SDIN    : in std_logic;
        I2S_SDOUT   : out std_logic;

        CS_RSTN     : out std_logic;

        led_red_n   : out std_logic;
        led_blue_n  : out std_logic;
        led_green_n : out std_logic;

        TX          : out std_logic
    );
end top_ping_ping;

architecture rtl of top_ping_ping is

    signal s_clk_100m   : std_logic;  
    signal s_rst_100m   : std_logic;
    signal s_rst_12m288 : std_logic;
    signal s_clk_12m288 : std_logic;

    signal s_scl_i      : std_logic;
    signal s_scl_o      : std_logic;
    signal s_scl_oe     : std_logic;
    signal s_sda_i      : std_logic;
    signal s_sda_o      : std_logic;
    signal s_sda_oe     : std_logic;

    signal s_time_now_us : unsigned(63 downto 0);
    
    signal s_err_init   : std_logic;
    signal s_done_init  : std_logic;
    
    signal s_debug_status : std_logic_vector(31 downto 0);
    
    signal arst_n         : std_logic;

begin
    
    i_top_clk_rst : entity CLK_LIB.top_clk_rst
    generic map(
    	G_SIM => G_SIM
    )
    port map(
        arst_n      => arst_n, 
        clk_12m     => clk_12mhz,
        clk_100m    => s_clk_100m,
        rst_100m    => s_rst_100m, 
        rst_12m288  => s_rst_12m288,  
        clk_12m288  => s_clk_12m288
    );
    
    arst_n <= not(arst);

    i_top_cs4272 : entity CS4272_LIB.top_cs4272
    port map(
        clk => s_clk_100m,
        rst => s_rst_100m,

        time_now_us => std_logic_vector(s_time_now_us),

        err_init    => s_err_init,
        done_init   => s_done_init,       

        -- interface I2C
        scl_i       => s_scl_i,
        scl_o       => s_scl_o,
        scl_oe      => s_scl_oe,
        sda_i       => s_sda_i,
        sda_o       => s_sda_o, 
        sda_oe      => s_sda_oe,

        -- I2S CS4272 interface
        rst_12m288  => s_rst_12m288,
        CS_RSTN     => CS_RSTN, 
        MCLK        => s_clk_12m288, -- Master clock
        LRCK        => I2S_LRCK, -- Left Right clock
        SCLK        => I2S_SCLK, -- serial data clock
        CS_SDIN     => I2S_SDOUT, 
        CS_SDOUT    => I2S_SDIN
    );

    I2S_MCLK <= s_clk_12m288;

    -- I2C tristate
    scl <= s_scl_o when s_scl_oe = '0' else 'Z';
    sda <= s_sda_o when s_sda_oe = '0' else 'Z';

    s_scl_i <= scl;
    s_sda_i <= sda;


    i_system_timer : entity system_timer_lib.system_timer
    port map(
        
        clk_100MHz      => s_clk_100m,
        rst             => s_rst_100m,
        time_now_raw    => open,
        time_now_us     => s_time_now_us
    );
    
    i_uart_debug_top : entity DEBUG_LIB.uart_debug_top
    generic map(
        GC_BAUDRATE     => 115200,
        GC_CLK_FREQ     => 100_000_000,
        G_DEBUG_WIDTH   => 32,
        G_N_MSG         => 3,
        G_GAP_MSG_DIV   => G_CAP_MSG_DEBUG
    )
    port map(
        clk => s_clk_100m,
        rst => s_rst_100m,
        
        data_reg(0) => (7 downto 0 => '0') & X"FACADE",
        data_reg(1) => std_logic_vector(s_time_now_us(31 downto 0)),
        data_reg(2) => s_debug_status,
        
        txd         => TX
    );

    s_debug_status <= (31 downto 2 => '0') & s_err_init & s_done_init;


end rtl; 

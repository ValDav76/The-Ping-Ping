library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity wrapper_i2s_rcv_tb is
    port(
        clk : in std_logic;
        rst : in std_logic;
        
        MCLK : in std_logic;
        
        sdin : in std_logic;
        lrck : out std_logic;
        sclk : out std_logic;
        
        s_axis_tdata    : out std_logic_vector(31 downto 0);
        s_axis_tvalid   : out std_logic;
        s_axis_tready   : in std_logic;
        s_axis_tuser    : out std_logic
    );
end entity;

library I2S_LIB;

architecture rtl of wrapper_i2s_rcv_tb is

    signal s_LRCK : std_logic;
    signal s_SCLK : std_logic;

begin

    i_i2s_clk : entity I2S_LIB.i2s_clk
    port map(
        MCLK => MCLK,
        rst  => rst,

        LRCK => s_LRCK,
        SCLK => s_SCLK,

        stable => open
    );
    
    LRCK <= s_LRCK;
    SCLK <= s_SCLK;
    
    i_i2s_rcv : entity I2S_LIB.i2s_axistream
    port map(
        clk => clk,
        rst => rst,
        
        sdin      => sdin,
        sclk      => s_SCLK,
        lrck      => s_LRCK,
        
        s_axis_tdata    => s_axis_tdata,
        s_axis_tvalid   => s_axis_tvalid,
        s_axis_tready   => s_axis_tready,
        s_axis_tuser    => s_axis_tuser
    );

end rtl;
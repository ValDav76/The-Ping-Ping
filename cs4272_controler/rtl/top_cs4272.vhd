library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library ping_ping_lib;
use ping_ping_lib.ping_ping_pkg.all; 

library cs4272_controler; 

library I2C_LIB;

library i2s_lib;

entity top_cs4272 is
    generic(
        G_DATA_WIDTH : integer := C_DATA_WIDTH
    ); 
    port(
        clk : in std_logic;
        rst : in std_logic;

        time_now_us : in std_logic_vector(63 downto 0);

        err_init    : out std_logic;
        done_init   : out std_logic; 

        -- -- interface axi stream
        -- m_axis_tdata    : in std_logic_vector(G_DATA_WIDTH-1 downto 0);
        -- m_axis_tready   : in std_logic;
        -- m_axis_tvalid   : out std_logic;
        -- m_axis_tlast    : out std_logic; 
        -- m_axis_tuser    : out std_logic; -- L ou R

        -- -- interface axi stream
        -- s_axis_tdata    : out std_logic_vector(G_DATA_WIDTH-1 downto 0);
        -- s_axis_tready   : out std_logic;
        -- s_axis_tvalid   : in  std_logic;
        -- s_axis_tlast    : in  std_logic; 
        -- s_axis_tuser    : in  std_logic; -- L ou R
        

        -- interface I2C
        scl_i       : in std_logic;
        scl_o       : out std_logic;
        scl_oe      : out std_logic;

        sda_i       : in std_logic;
        sda_o       : out std_logic; 
        sda_oe      : out std_logic;

        -- I2S CS4272 interface
        rst_12m288  : in std_logic;
        CS_RSTN     : out std_logic;
        MCLK        : in std_logic; -- Master clock
        LRCK        : out std_logic; -- Left Right clock
        SCLK        : out std_logic; -- serial data clock
        CS_SDIN     : out std_logic; 
        CS_SDOUT    : in std_logic

    );
end entity; 


architecture rtl of top_cs4272 is 
    
    signal s_I2S_clk_stable : std_logic;
    signal s_done_init      : std_logic;

    signal s_req        : std_logic; 
    signal s_rw         : std_logic;
    signal s_dev_addr   : std_logic_vector(6 downto 0);
    signal s_reg_addr   : std_logic_vector(7 downto 0);
    signal s_wr_data    : std_logic_vector(7 downto 0);
    signal s_busy       : std_logic; 
    signal s_done       : std_logic; 
    signal s_rd_data    : std_logic_vector(7 downto 0);
    signal s_err        : std_logic; 



    signal stable_ff_1  : std_logic;
    signal stable_ff_2  : std_logic;

    attribute ASYNC_REG : string;
    attribute ASYNC_REG of stable_ff_1 : signal is "TRUE";
    attribute ASYNC_REG of stable_ff_2 : signal is "TRUE";


begin

    done_init <= s_done_init;

    -- TEMPORAIRE
    CS_SDIN <= '1';

    i_cs4272_init : entity cs4272_controler.CS4272_init
    port map(
        clk => clk, 
        rst => rst,
        time_now_us     => unsigned(time_now_us),
        I2S_clk_stable  => stable_ff_2, 
        CS_rst_n        => CS_RSTN, 
        err_init        => err_init, 
        done_init       => s_done_init,
        req             => s_req, 
        rw              => s_rw,
        dev_addr        => s_dev_addr,
        reg_addr        => s_reg_addr,
        wr_data         => s_wr_data,
        busy            => s_busy, 
        done            => s_done,
        rd_data         => open,
        err             => s_err
    );

    i_i2s_clk : entity i2s_lib.i2s_clk
    port map(
        MCLK    => MCLK,
        rst     => rst_12m288,
        LRCK    => LRCK,
        SCLK    => SCLK,
        stable  => s_I2S_clk_stable
    );

    p_stable_sync : process(clk, rst)
    begin
        if rst = '1' then 
            stable_ff_1 <= '0'; 
            stable_ff_2 <= '0';
        elsif rising_edge(clk) then 
            stable_ff_1 <= s_I2S_clk_stable;
            stable_ff_2 <= stable_ff_1;
        end if;
    end process p_stable_sync;

    i_i2c : entity I2C_LIB.top_i2c_seq
    port map(
    	clk             => clk,
    	rst             => rst,
    	req             => s_req,
    	rw              => s_rw,
    	dev_addr        => s_dev_addr,
    	reg_addr        => s_reg_addr,
    	wr_data         => s_wr_data,
    	busy            => s_busy,
    	done            => s_done,
    	rd_data         => s_rd_data,
    	err             => s_err,
    	scl_pad_i       => scl_i,
    	scl_pad_o       => scl_o,
    	scl_padoen_o    => scl_oe,
    	sda_pad_i       => sda_i,
    	sda_pad_o       => sda_o,
    	sda_padoen_o    => sda_oe
    );
    
    
end architecture rtl;
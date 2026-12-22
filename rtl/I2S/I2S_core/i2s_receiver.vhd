library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity i2s_axistream is
    generic(
        WIDTH : integer := 32;
        NB_FF_SYNC : integer := 2
    );
    port(
        clk : in std_logic;
        rst : in std_logic;
        
        sdin     : in std_logic;
        sclk      : in std_logic;
        lrck      : in std_logic;
        
        s_axis_tdata     : out std_logic_vector;
        s_axis_tvalid     : out std_logic;
        s_axis_tready   : in std_logic;
        s_axis_tuser     : out std_logic
    );
end i2s_axistream;

architecture rtl of i2s_axistream is

    signal sdin_ff_sync : std_logic_vector(NB_FF_SYNC-1 downto 0);
    signal sclk_ff_sync : std_logic_vector(NB_FF_SYNC downto 0);
    signal lrck_ff_sync : std_logic_vector(NB_FF_SYNC downto 0);
    
    signal s_data_vec : std_logic_vector(WIDTH-1 downto 0);
    signal s_data_sampled : std_logic_vector(WIDTH-1 DOWNTO 0);
    
    signal s_sdata_sampled : std_logic;
    
    signal s_tvalid : std_logic;
    
    signal s_new_sample : std_logic;
    
    type t_fsm_detect is (WAIT_RISE, WAIT_SAMPLE);
    signal s_fsm_detect : t_fsm_detect;
    
    signal s_init : std_logic;
    
begin

    p_ff_sync : process(clk)
    begin
    
        If rising_edge(clk) then
            If rst='1' then
                sdin_ff_sync <= (others => '0' );
                sclk_ff_sync <= (others => '0' );
                lrck_ff_sync <= (others => '0' );
            else 
                sdin_ff_sync(0) <= sdin;
                sdin_ff_sync(NB_FF_SYNC-1 downto 1) <= sdin_ff_sync(NB_FF_SYNC-2 downto 0);
                
                lrck_ff_sync(0) <= lrck;
                lrck_ff_sync(NB_FF_SYNC downto 1) <= lrck_ff_sync(NB_FF_SYNC-1 downto 0);
                
                sclk_ff_sync(0) <= sclk;
                sclk_ff_sync(NB_FF_SYNC downto 1) <= sclk_ff_sync(NB_FF_SYNC-1 downto 0);
            end if;
        end if;
    
    end process p_ff_sync;
    
    p_deserializer : process(clk)
    begin
        If rising_edge(clk) then
            If rst='1' then
                s_data_vec <= (others => '0');
                s_sdata_sampled <= '0';
            else
                s_sdata_sampled <= '0';
                If sclk_ff_sync(sclk_ff_sync'high) = '0' and sclk_ff_sync(sclk_ff_sync'high-1) = '1' then
                    s_data_vec(0) <= sdin_ff_sync(sdin_ff_sync'high);
                    s_data_vec(WIDTH-1 downto 1) <= s_data_vec(WIDTH-2 downto 0);
                    
                    s_sdata_sampled <= '1';
                end if;
            end if;
        end if;
    
    end process p_deserializer;
    
    p_sample_detection : process(clk)
    begin
    
        if rising_edge(clk) then
            If rst='1' then 
                s_new_sample <= '0';
                s_fsm_detect <= WAIT_RISE;
                s_data_sampled <= (others => '0');
                s_init <= '0';
            else
                s_new_sample <= '0';
                case s_fsm_detect is
                    when WAIT_RISE => 
                    
                        if lrck_ff_sync(lrck_ff_sync'high) = '0' and lrck_ff_sync(lrck_ff_sync'high-1) = '1' then
                            s_fsm_detect <= WAIT_SAMPLE;
                        end if;
                
                        if lrck_ff_sync(lrck_ff_sync'high) = '1' and lrck_ff_sync(lrck_ff_sync'high-1) = '0' then
                            s_fsm_detect <= WAIT_SAMPLE;
                        end if;
                    
                    when WAIT_SAMPLE =>
                        if s_sdata_sampled = '1' then
                            s_data_sampled <= s_data_vec;
                            s_fsm_detect <= WAIT_RISE;
 
                            if s_init = '1' then
                                s_new_sample <= '1';
                            else
                                if lrck_ff_sync(lrck_ff_sync'high) = '0' then
                                    s_init <= '1';
                                end if;
                            end if;
                        end if;
                    
                end case;
                
            end if;
        end if;
    
    end process p_sample_detection;
    
    p_send_axis : process(clk)
    begin
        if rising_edge(clk) then
            if rst='1' then 
                s_tvalid <= '0';
             else
             
                 if s_new_sample = '1' then
                     s_tvalid <= '1';
                     s_axis_tuser <= not(lrck_ff_sync(lrck_ff_sync'high));
                 end if;
                 
                 if s_axis_tready = '1' and s_tvalid = '1' then
                     s_tvalid <= '0';
                 end if;
                 
             end if;
        end if;
    end process;
    s_axis_tvalid  <= s_tvalid;
    s_axis_tdata <= s_data_sampled;

end rtl;

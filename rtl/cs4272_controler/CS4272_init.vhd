library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity CS4272_init is 
    generic(
        G_DELAY_PWR_UP_SEQ  : integer := 1000; 
        G_CS4272_ADDR       : std_logic_vector(6 downto 0) := "0010000"
    );
    port(
        clk : in std_logic;
        rst : in std_logic;

        time_now_us     : in unsigned(63 downto 0); 
        I2S_clk_stable  : in std_logic; -- ! provient du domaine à 12.288MHz

        CS_rst_n        : out std_logic; 

        err_init        : out std_logic; 
        done_init       : out std_logic;

        req             : out std_logic;
        rw              : out std_logic; -- 0 = READ | 1 = WRITE
        dev_addr        : out std_logic_vector(6 downto 0);
        reg_addr        : out std_logic_vector(7 downto 0);
        wr_data         : out std_logic_vector(7 downto 0);

        busy            : in std_logic;
        done            : in std_logic;
        rd_data         : in std_logic_vector(7 downto 0);
        err             : in std_logic
    ); 
end entity;

architecture rtl of CS4272_init is 

    type t_fsm_state is ( 
        WAIT_STABLE,
        BRING_RESET,
        WAIT_BRING_RST,
        SEND_CTRL_PORT_MODE_ENABLE,
        WAIT_CTRL_PORT_MODE_ENABLE,
        ERROR_INIT, 
        WAIT_PWR_UP,
        SEND_CHIP_ID,
        WAIT_CHIP_ID,
        END_INIT
    );

    signal fsm : t_fsm_state;

    signal stable_ff1 : std_logic;
    signal stable_ff2 : std_logic;

    signal wait_cnt : integer range 0 to 63;
begin 

    p_stable_sync : process(clk) 
    begin
        if rising_edge(clk) then 
            if rst = '1' then
                stable_ff1 <= '0'; 
                stable_ff2 <= '0';
            else
                stable_ff1 <= I2S_clk_stable;
                stable_ff2 <= stable_ff1;
            end if; 
        end if; 
    end process p_stable_sync; 

    p_fsm : process(clk)
    begin
        if rising_edge(clk) then
            if rst = '1' then
                fsm <= WAIT_STABLE;

                CS_rst_n <= '0'; 
                req      <= '0';
                done_init <= '0'; 
                err_init  <= '0';

                wait_cnt <= 0;

            else 
                req <= '0'; 

                case fsm is 
                    when WAIT_STABLE => 
                        if stable_ff2 = '1' then 
                            fsm <= BRING_RESET;
                        end if; 

                    when BRING_RESET => 
                        CS_rst_n <= '1';
                        fsm <= WAIT_BRING_RST;

                    when WAIT_BRING_RST =>
                        if time_now_us(0) = '0' then
                            wait_cnt <= wait_cnt + 1;
                        end if; 

                        if wait_cnt = 63 then 
                            fsm <= SEND_CTRL_PORT_MODE_ENABLE;
                        end if;
                    
                    when SEND_CTRL_PORT_MODE_ENABLE => 
                        if busy = '0' then
                            req      <= '1'; 
                            rw       <= '1'; 
                            reg_addr <= X"07";
                            wr_data  <= X"03";
                            fsm      <= WAIT_CTRL_PORT_MODE_ENABLE;
                        end if; 
                    
                    when WAIT_CTRL_PORT_MODE_ENABLE =>

                        if err = '1' then 
                            fsm <= ERROR_INIT;
                            err_init <= '1'; 
                        end if;

                        if done = '1' then
                            fsm <= WAIT_PWR_UP; 
                        end if;

                    when WAIT_PWR_UP => 
                        if time_now_us = G_DELAY_PWR_UP_SEQ-1 then 
                            done_init <= '1'; 
                            fsm <= SEND_CHIP_ID; 
                        end if;

                    when SEND_CHIP_ID =>
                        if busy = '0' then
                            req      <= '1'; 
                            rw       <= '0'; 
                            reg_addr <= X"08";
                            fsm      <= WAIT_CHIP_ID;
                        end if; 
                    
                    when WAIT_CHIP_ID => 

                        if err = '1' then 
                            fsm <= ERROR_INIT;
                        end if;

                        if done = '1' then
                            if rd_data = X"00" then
                                fsm <= END_INIT;
                            else 
                                fsm <= ERROR_INIT;
                            end if;
                        end if;

                    when ERROR_INIT =>
                        err_init <= '1'; 

                    when END_INIT => 
                        done_init <= '1'; 

                    when others => 
                        fsm <= ERROR_INIT;
                        
                end case;
            end if; 
        end if;
    end process p_fsm;

    dev_addr <= G_CS4272_ADDR;

end rtl;
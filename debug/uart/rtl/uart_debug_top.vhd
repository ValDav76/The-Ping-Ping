library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library DEBUG_LIB;
use DEBUG_LIB.debug_pkg.all; 

entity uart_debug_top is
    generic(
        GC_BAUDRATE     : integer := 115200;
        GC_CLK_FREQ     : integer := 100_000_000; 
        G_DEBUG_WIDTH   : integer := 32;
        G_N_MSG         : integer := 3;
        G_GAP_MSG_DIV   : integer := 10_000_000
    ); 
    port(
        clk : in std_logic;
        rst : in std_logic;

        data_reg : in slv_array(G_N_MSG-1 downto 0)(G_DEBUG_WIDTH-1 downto 0); 
        
        txd      : out std_logic
    );
end entity uart_debug_top;

architecture rtl of uart_debug_top is
    
    signal cnt_gap_msg      : integer range 0 to G_GAP_MSG_DIV-1;

    signal cnt_send_msg     : integer range 0 to G_N_MSG-1;
    
    constant nb_byte_uart   : integer := (G_DEBUG_WIDTH/8);
    signal cnt_byte         : integer range 0 to nb_byte_uart-1;

    type t_send_msg_state   is (IDLE, SEND, SENDING);
    signal send_msg_fsm     : t_send_msg_state;

    signal s_tdata  : std_logic_vector(7 downto 0);
    signal s_tvalid : std_logic;
    signal s_tready : std_logic;

    signal data_reg_latched : std_logic_vector(G_DEBUG_WIDTH-1 downto 0);

begin 

    i_uart_tx : entity DEBUG_LIB.uart_tx
    generic map(
        GC_BAUDRATE => GC_BAUDRATE,
        GC_CLK_FREQ => GC_CLK_FREQ
    )
    port map(
        clk                    => clk,
        rst                    => rst,
        txd                    => txd,
        s_axis_transmit_tdata  => s_tdata,
        s_axis_transmit_tvalid => s_tvalid,
        s_axis_transmit_tready => s_tready
    );

    p_timer_gen : process(clk, rst)
    begin
        if rst = '1' then
            cnt_gap_msg      <= 0;
            cnt_send_msg     <= 0;
            cnt_byte         <= 0;
            send_msg_fsm     <= IDLE;
            s_tvalid         <= '0';
            s_tdata          <= (others => '0');
            data_reg_latched <= (others => '0');

        elsif rising_edge(clk) then

            case send_msg_fsm is

                when IDLE =>
                    s_tvalid <= '0';

                    if cnt_gap_msg = G_GAP_MSG_DIV-1 then
                        cnt_gap_msg      <= 0;
                        cnt_send_msg     <= 0;
                        cnt_byte         <= 0;
                        data_reg_latched <= data_reg(0);
                        send_msg_fsm     <= SEND;
                    else
                        cnt_gap_msg <= cnt_gap_msg + 1;
                    end if;

                when SEND =>
                    s_tdata <= data_reg_latched(
                        G_DEBUG_WIDTH - 1 - cnt_byte*8
                        downto
                        G_DEBUG_WIDTH - 8 - cnt_byte*8
                    );

                    s_tvalid <= '1';
                    send_msg_fsm <= SENDING;

                when SENDING =>
                    if s_tvalid = '1' and s_tready = '1' then
                        s_tvalid <= '0';

                        if cnt_byte = nb_byte_uart-1 then
                            cnt_byte <= 0;

                            if cnt_send_msg = G_N_MSG-1 then
                                cnt_send_msg <= 0;
                                send_msg_fsm <= IDLE;
                            else
                                cnt_send_msg <= cnt_send_msg + 1;
                                data_reg_latched <= data_reg(cnt_send_msg + 1);
                                send_msg_fsm <= SEND;
                            end if;

                        else
                            cnt_byte <= cnt_byte + 1;
                            send_msg_fsm <= SEND;
                        end if;
                    end if;

            end case;
        end if;
    end process p_timer_gen;


end rtl;
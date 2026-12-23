* Cuatro sensores Hall a 45 grados alrededor de la rueda de la veleta (van fuera de la placa, en J3 a J6)
XHA vdd 0 ha b_a HALL
XHB vdd 0 hb b_b HALL
XHC vdd 0 hc b_c HALL
XHD vdd 0 hd b_d HALL
XRN6 vdd vdd vdd vdd hc hb hd ha RN_10k
* Mitad 1 (C, D): N si ambos en 0, S si ambos en 1. Mitad 2 (A, B): O si ambos en 0, E si ambos en 1.
* Cada mitad trabaja solo mientras su letra tiene corriente: DS1_N la primera y DS3_N la segunda
XU5 ds1_n hc hd n_n nc_1 nc_2 s_n 0 e_n nc_3 nc_4 o_n hb ha ds3_n vdd SN74HC139
XQ5 ds1_n vdd a1 AO3401A
XQ6 ds3_n vdd a2 AO3401A
* Segmentos que comparten varias letras: K_AB = S, E, O; K_D = N, S, O; K_G = N, E, O; K_OP = S, E; K_C = N, O; K_H = todas
XU6 n_n s_n s_n e_n o_n k_ab 0 k_g n_n o_n e_n k_d o_n vdd SN74HC11
XU7 k_ab k_ab k_ef e_n s_n k_op 0 k_h k_op k_c k_c o_n n_n vdd SN74HC08
XRN3 k_c k_op k_ef k_op l_o l_f l_p l_c RN_680
XRN4 k_g n_n k_h n_n l_l l_h l_r l_g RN_680
XRN5 k_ab k_ef k_ab k_d l_d l_a l_e l_b RN_680
XDS2 l_f nc_t nc_s a1 nc_dp l_g l_r l_d l_e a2 l_b nc_n l_a nc_14 l_h l_p l_c nc_m l_l l_o FJ3291BH
C12 vdd 0 100n
C13 vdd 0 100n
C14 vdd 0 100n
C15 vdd 0 100n

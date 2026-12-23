* Ventana de medida: T = 0,693*(RV1 + R1 + 2*R2)*C3
XRV1 rt vdd vdd POT2M
R1 rt dis 1.2meg
R2 dis ct 1k
C3 ct 0 1u
XU2 0 ct ventana vdd cv ct dis vdd TLC555
C4 cv 0 10n
* Al cerrar la ventana se retiene la cuenta; el flanco de subida pone el contador en cero
R3 ventana mra 1k
C5 mra 0 220p
C6 mra mr 100p
R4 mr 0 47k
* Sensor de las copas (fuera de la placa, en J2), filtro de entrada y contador de tres dígitos
XHV vdd 0 vel b_vel HALL
R6 vdd vel 10k
R7 vel pulsos 10k
C11 pulsos 0 100p
* Calibración: la frecuencia conocida que entra por F (J7) manda sobre el sensor
R8 cal_f pulsos 1k
XU3 ds2_n ds1_n osc_b osc_a q3 q2 q1 0 q0 ventana 0 pulsos mr nc_of ds3_n vdd XD4553
C7 osc_a osc_b 1n
XU4 q1 q2 vdd vdd 0 q3 q0 0 o_e o_d o_c o_b o_a o_g o_f vdd CD4511
XRN1 o_b o_c o_d o_e s_e s_d s_c s_b RN_330
XRN2 dp_c o_f o_g o_a s_a s_g s_f s_dp RN_330
XDS1 s_e s_d s_dp s_c s_g nc_ds1 s_b k3 k2 s_f s_a k1 SP420561N
XQ1 ds3_n k1 0 MMBT3906
XQ2 ds2_n k2 0 MMBT3906
XQ3 ds1_n k3 0 MMBT3906
R5 ds2_n dp_b 22k
XQ4 dp_b vdd dp_c MMBT3906
C8 vdd 0 100n
C9 vdd 0 100n
C10 vdd 0 100n

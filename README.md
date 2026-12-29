<p><picture><source media="(prefers-color-scheme: dark)" srcset="assets/name-dark.svg"><img align="top" width="100%" src="assets/name-light.svg" alt="Kartikey Tiwari"></picture></p>

I'm an electronics student at NIT Goa. I build things that sense, compute or transmit, usually because a problem was bugging me and sometimes because it's fun.

Every one of them runs at some frequency, so that's how this page is arranged. The line below starts at 1 Hz and climbs until it turns into light. Click any stretch of it to open the project.

<p><a href="https://github.com/kartikeyy12/Momentum-basedAttitudeControlSimulator"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/adcs-dark.svg"><img align="top" width="100%" src="assets/adcs-light.svg" alt="0.95 Hz. CubeSat attitude control. Points a small satellite by spinning a wheel inside it. Designed, 3D printed and running on a bearing."></picture></a><a href="https://github.com/kartikeyy12/aqsense-power-quality-sentinel"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/aqsense-dark.svg"><img align="top" width="100%" src="assets/aqsense-light.svg" alt="50 Hz. AQSense. Watches the mains for sags, surges and drift using only analog chips. No microcontroller. Simulated in LTspice."></picture></a><a href="https://github.com/kartikeyy12/hushwave-speech-denoiser"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/hushwave-dark.svg"><img align="top" width="100%" src="assets/hushwave-light.svg" alt="16 kHz. HushWave. Takes steady noise out of speech, live on an ESP32-S3. Noisy on the left, after HushWave on the right."></picture></a><a href="mailto:kartikey120207@gmail.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/gap-dark.svg"><img align="top" width="100%" src="assets/gap-light.svg" alt="30 kHz to 10 MHz. Nothing here yet. If you have a problem that lives in this band, or in any other, email me."></picture></a><a href="https://github.com/kartikeyy12/campus-tap"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/campustap-dark.svg"><img align="top" width="100%" src="assets/campustap-light.svg" alt="13.56 MHz. campus-tap. One NFC card for attendance, meals and payments. The server is tested. The card reader is next."></picture></a><a href="https://github.com/kartikeyy12/riscv-soc-fault-tolerant"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/riscv-dark.svg"><img align="top" width="100%" src="assets/riscv-light.svg" alt="27 MHz. Lockstep RISC-V cores. Two cores run the same program and compare answers every cycle. Here, the second one gets a bit wrong."></picture></a><a href="https://github.com/kartikeyy12/GFSK-Digital-Walkie-Talkie"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/walkie-dark.svg"><img align="top" width="100%" src="assets/walkie-light.svg" alt="2.4 GHz. GFSK walkie-talkie. Voice over a digital radio, modeled in MATLAB first and then built. Loose waves are 0, tight waves are 1."></picture></a><a href="https://github.com/kartikeyy12/wraith"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/wraith-dark.svg"><img align="top" width="100%" src="assets/wraith-light.svg" alt="2.46 GHz. Wraith. Finds a person in a room by how they disturb the WiFi. In progress, tested on synthetic data so far."></picture></a><a href="https://framesbykartikey.vercel.app"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/light-dark.svg"><img align="top" width="100%" src="assets/light-light.svg" alt="500 THz. Photography. The only band on this page you can see, so I take pictures of it."></picture></a></p>

Two more run at camera speed. [nav-detect-distance](https://github.com/kartikeyy12/nav-detect-distance) finds traffic cones and works out how far away they are, and its detector runs at 81 FPS on a laptop CPU. The other I can't link to: a YOLO and DeepStream vision pipeline on a Jetson Orin Nano, built at 30+ FPS while I was a trainee engineer at QuickPay.

Off the chart, I'm Vice-President of the photography club at NIT Goa and I help run the SPIE student chapter.

**I'm open to internships in embedded systems, edge AI and FPGA/RF.** The quickest way to reach me is [email](mailto:kartikey120207@gmail.com). There's more on my [portfolio](https://kartikeybuilds.vercel.app/), [LinkedIn](https://www.linkedin.com/in/kartikey-tiwari-319047342/) and [Hackster](https://www.hackster.io/kartikey-tiwari).

<details>
<summary>What the line is actually drawing</summary>
<br>

None of the traces are decoration. [`draw/draw.py`](draw/draw.py) computes each one from the kind of signal that project deals with.

| Frequency | Trace |
|---|---|
| 0.95 Hz | Step response of the CubeSat's lead controller. The thin line overshoots by 18.8%. The thick one adds the prefilter that fixed it. |
| 50 Hz | Mains voltage with a sag below 180 V, a swell above 260 V, then a drift in frequency. The dotted lines are AQSense's alarm limits. |
| 16 kHz | A recorded voice with noise added at 5 dB SNR. The left half is what goes in, and the right half is what HushWave's own code gives back. |
| 13.56 MHz | An NFC reader's wake-up command, sent as gaps in its carrier, and then a card answering. |
| 27 MHz | The bits of two RISC-V instructions, run on both cores, with one bit flipped in the second. |
| 2.4 GHz | GFSK, 40 bits of ASCII. It says something, and you can decode it by eye. |
| 2.46 GHz | A model of the 52 WiFi subcarriers Wraith listens to, while someone walks through. |
| 500 THz | Visible light from 700 nm to 400 nm, with each color at its relative wavelength. |

The letters follow the same rule: long wavelengths get wide type, short ones get narrow type. In my name at the top, the final *i* sits where visible light falls on the scale.

Several of these were team projects. HushWave was built with Karun Raikar and Kathan Kuchekar, the CubeSat controller with Kathan Kuchekar and Mayuresh Nalavade, AQSense with Kathan Kuchekar, and the walkie-talkie with Karun Raikar, Kathan Kuchekar, Palak and Mayuresh Nalavade.

</details>

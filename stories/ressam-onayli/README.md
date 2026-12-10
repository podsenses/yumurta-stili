# Ressam (yarı otomatik): onaylı klasik hikâye + onaylı açılış
Hikâye sahneleri elle kurulmuş `ressam-klasik` videosundan gelir (out/ressam-onayli.mp4 = ressam-klasik.mp4, audio/mix.wav onun sesi).
Açılış/giriş `ressam-tam`'dan (plan.json rolüyle). sahne.json: OTURAK, FLOOR, BASLA (klasik kâğıttan belirerek açıldığı için 1,5 sn atlanır).
`python tools/gecis.py gecis stories/ressam-onayli && python tools/gecis.py birlestir stories/ressam-onayli`

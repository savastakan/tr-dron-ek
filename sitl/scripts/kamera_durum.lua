-- A0: sanal kameranın video durumunu STATUSTEXT ile bildirir (CAM1_TYPE=7, Scripting arka ucu).
-- Değişiklik olduğunda "KAMERA video=0/1 ham=..." ve "KAMERA foto=N" gönderir.
-- recording_video() tamsayı döndürüyor; Lua'da 0 doğru sayıldığı için açıkça karşılaştırılır.
local son_video = -1
local foto = 0
local function guncelle()
  local d = camera:get_state(0)
  if d then
    local ham = d:recording_video()
    local v = (ham == true or ham == 1) and 1 or 0
    local artis = d:take_pic_incr()
    if artis ~= foto then
      foto = artis
      gcs:send_text(6, string.format("KAMERA foto=%d", foto))
    end
    if v ~= son_video then
      son_video = v
      gcs:send_text(6, string.format("KAMERA video=%d ham=%s", v, tostring(ham)))
    end
  end
  return guncelle, 200
end
return guncelle, 1000

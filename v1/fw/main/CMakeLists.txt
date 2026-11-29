idf_component_register(SRCS "main.c" "epd.c" "gfx.c" "ui.c" "net.c" "sensors.c" "fonts.c"
                       INCLUDE_DIRS "."
                       REQUIRES esp_driver_gpio esp_driver_spi esp_driver_i2c esp_adc esp_wifi esp_netif
                                esp_event esp_http_server nvs_flash esp_timer)

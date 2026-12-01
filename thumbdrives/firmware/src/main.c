/*
 * ISM Thumb Drive — SPI NOR startup self-test.
 * Full USB MSC is a follow-up. Module pad N → GP(N-2).
 */
#include "pico/stdlib.h"
#include "hardware/gpio.h"
#include "tusb.h"

#define PIN_FLASH_CLK  0  /* pad 2 */
#define PIN_FLASH_MOSI 1  /* pad 3 */
#define PIN_FLASH_MISO 2  /* pad 4 */
#define PIN_FLASH_CS   3  /* pad 5 */
#define PIN_LED        17 /* pad 19 */

static uint8_t flash_transfer(uint8_t output) {
  uint8_t input = 0;
  for (uint8_t mask = 0x80; mask != 0; mask >>= 1) {
    gpio_put(PIN_FLASH_MOSI, (output & mask) != 0);
    busy_wait_us_32(1);
    gpio_put(PIN_FLASH_CLK, 1);
    busy_wait_us_32(1);
    input = (uint8_t)((input << 1) | gpio_get(PIN_FLASH_MISO));
    gpio_put(PIN_FLASH_CLK, 0);
  }
  return input;
}

static bool flash_self_test(void) {
  gpio_put(PIN_FLASH_CS, 0);
  flash_transfer(0x9f);
  uint8_t manufacturer = flash_transfer(0);
  uint8_t memory_type = flash_transfer(0);
  uint8_t capacity = flash_transfer(0);
  gpio_put(PIN_FLASH_CS, 1);

  // Winbond W25Q32JV with the standard SPI device ID.
  return manufacturer == 0xef && memory_type == 0x40 && capacity == 0x16;
}

void tud_hid_report_complete_cb(uint8_t i, uint8_t const *r, uint16_t n) {
  (void)i; (void)r; (void)n;
}
uint16_t tud_hid_get_report_cb(uint8_t i, uint8_t id, hid_report_type_t t, uint8_t *b, uint16_t n) {
  (void)i; (void)id; (void)t; (void)b; (void)n; return 0;
}
void tud_hid_set_report_cb(uint8_t i, uint8_t id, hid_report_type_t t, uint8_t const *b, uint16_t n) {
  (void)i; (void)id; (void)t; (void)b; (void)n;
}

int main(void) {
  gpio_init(PIN_LED); gpio_set_dir(PIN_LED, GPIO_OUT); gpio_put(PIN_LED, 0);

  // The PCB pin order does not match the RP2040 SPI0 pin functions.
  gpio_init(PIN_FLASH_CS);
  gpio_put(PIN_FLASH_CS, 1);
  gpio_set_dir(PIN_FLASH_CS, GPIO_OUT);
  gpio_init(PIN_FLASH_CLK);
  gpio_set_dir(PIN_FLASH_CLK, GPIO_OUT);
  gpio_init(PIN_FLASH_MOSI);
  gpio_set_dir(PIN_FLASH_MOSI, GPIO_OUT);
  gpio_init(PIN_FLASH_MISO);

  sleep_ms(10);
  bool flash_ok = flash_self_test();
  tusb_init();

  while (true) {
    tud_task();
    // Preserve the 80 ms heartbeat on success and hold the LED on on failure.
    gpio_put(PIN_LED, !flash_ok || time_us_64() % 1000000 < 80000);
    sleep_ms(1);
  }
}

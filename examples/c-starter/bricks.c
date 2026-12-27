/* Brick Break, the example game of the C starter kit. See docs/c-starter-kit.md */
#include "mindset.h"

enum { BLACK, NAVY, GREEN, CYAN, RED, PURPLE, ORANGE, GREY, YELLOW = 14, WHITE };
enum { COLUMNS = 10, ROWS = 5, BRICK_W = 32, BRICK_H = 10, TOP = 24 };
enum { PADDLE_W = 48, PADDLE_Y = 184, PADDLE_SPEED = 5, BALL = 8 };

static const unsigned colors[16] = {
    MS_COLOR(0, 0, 0, 0), MS_COLOR(1, 0, 0, 2), MS_COLOR(2, 0, 5, 0), MS_COLOR(3, 0, 5, 6),
    MS_COLOR(4, 6, 0, 0), MS_COLOR(5, 5, 0, 5), MS_COLOR(6, 7, 3, 0), MS_COLOR(7, 5, 5, 5),
    MS_COLOR(8, 2, 2, 2), MS_COLOR(9, 2, 2, 7), MS_COLOR(10, 2, 7, 2), MS_COLOR(11, 2, 7, 7),
    MS_COLOR(12, 7, 2, 2), MS_COLOR(13, 7, 2, 7), MS_COLOR(14, 7, 7, 0), MS_COLOR(15, 7, 7, 7)
};
static const unsigned char row_colors[ROWS] = { RED, ORANGE, YELLOW, GREEN, CYAN };

/* One hexadecimal digit per pixel. Color 0 is see-through. */
MS_PIXELS ball_pixels[] = {
    0x00, 0xFF, 0xFF, 0x00,
    0x0F, 0xFF, 0xFF, 0x70,
    0xFF, 0xFF, 0xFF, 0x77,
    0xFF, 0xFF, 0xFF, 0x77,
    0xFF, 0xFF, 0xF7, 0x77,
    0xFF, 0xFF, 0x77, 0x77,
    0x07, 0x77, 0x77, 0x70,
    0x00, 0x77, 0x77, 0x00
};

static ms_sprite ball = MS_SPRITE(ball_pixels, 4, 0, 0, BALL, BALL);
static unsigned char bricks[ROWS][COLUMNS];
static int bricks_left, dx, dy, paddle, heading, lives, level, stuck;
static unsigned score;
static int fire, quit;

static void read_input(void)
{
    static int stick;
    int joystick = ms_joystick(), key;

    fire = joystick & (MS_BUTTON1 | MS_BUTTON2);
    while ((key = ms_key()) != 0) {
        if (key == MS_KEY_ESC)
            quit = 1;
        else if (key == ' ')
            fire = 1;
        else                                    /* any other key stops the paddle */
            heading = key == MS_KEY_LEFT ? -PADDLE_SPEED : key == MS_KEY_RIGHT ? PADDLE_SPEED : 0;
    }
    if (joystick & (MS_LEFT | MS_RIGHT)) {
        heading = joystick & MS_LEFT ? -PADDLE_SPEED : PADDLE_SPEED;
        stick = 1;
    } else if (stick) {                         /* joystick let go */
        heading = 0;
        stick = 0;
    }
}

/* Wait for the button or the space bar, but ignore them for the first half second. */
static void ask(const char *title)
{
    int wait = 30;

    ms_text((40 - 11) / 2, 13, title);
    ms_text((40 - 21) / 2, 15, "PRESS SPACE OR BUTTON");
    do {
        ms_frame();
        read_input();
        if (wait)
            wait--;
    } while (!quit && (wait || !fire));
}

static void show_status(void)
{
    ms_text(1, 0, "SCORE");
    ms_number(7, 0, score, 5);
    ms_text(16, 0, "LEVEL");
    ms_number(22, 0, level, 2);
    ms_text(31, 0, "LIVES");
    ms_number(37, 0, lives, 1);
}

static void new_level(void)
{
    int row, column;

    level++;
    ms_clear(NAVY);
    ms_box(0, 0, 320, 8, BLACK);
    for (row = 0; row < ROWS; row++)
        for (column = 0; column < COLUMNS; column++) {
            bricks[row][column] = 1;
            ms_box(column * BRICK_W + 1, TOP + row * BRICK_H + 1, BRICK_W - 2, BRICK_H - 2,
                   row_colors[row]);
        }
    bricks_left = ROWS * COLUMNS;
    stuck = 1;
    ball.y = PADDLE_Y - BALL;
    show_status();
}

/* Is there a brick at this point? Take it away. */
static int hit(int x, int y)
{
    int column = x / BRICK_W, row = (y - TOP) / BRICK_H;

    if (y < TOP || row >= ROWS || x < 0 || column >= COLUMNS || !bricks[row][column])
        return 0;
    bricks[row][column] = 0;
    bricks_left--;
    score += 10 * (ROWS - row);
    ms_box(column * BRICK_W, TOP + row * BRICK_H, BRICK_W, BRICK_H, NAVY);
    ms_play(1, 440 + 110 * (ROWS - row), 200, 4);
    show_status();
    return 1;
}

static void move_ball(void)
{
    int middle = BALL / 2, edge;

    if (stuck) {                                /* it sits on the paddle until you fire */
        ball.x = paddle + PADDLE_W / 2 - middle;
        ball.y = PADDLE_Y - BALL;
        if (fire) {
            stuck = 0;
            dx = ms_random(2) ? 1 : -1;
            dy = level < 3 ? -2 : -3;
        }
        return;
    }
    ball.x += dx;
    if (ball.x < 0 || ball.x > 320 - BALL) {
        ball.x = ball.x < 0 ? 0 : 320 - BALL;
        dx = -dx;
        ms_play(2, 330, 120, 2);
    } else {                                    /* both corners of the side in front */
        edge = ball.x + (dx > 0 ? BALL - 1 : 0);
        if (hit(edge, ball.y) | hit(edge, ball.y + BALL - 1))
            dx = -dx;
    }
    ball.y += dy;
    if (ball.y < 8) {
        ball.y = 8;
        dy = -dy;
        ms_play(2, 330, 120, 2);
    } else {
        edge = ball.y + (dy > 0 ? BALL - 1 : 0);
        if (hit(ball.x, edge) | hit(ball.x + BALL - 1, edge))
            dy = -dy;
    }
    if (dy > 0 && ball.y + BALL >= PADDLE_Y && ball.y < PADDLE_Y
        && ball.x + BALL > paddle && ball.x < paddle + PADDLE_W) {
        dy = -dy;                               /* the paddle's edges give a flatter angle */
        dx = (ball.x + middle - paddle) / 8 - 3;
        if (dx >= 0)
            dx++;
        ball.y = PADDLE_Y - BALL;
        ms_play(2, 220, 200, 3);
    }
    if (ball.y > 200 - BALL) {
        lives--;
        stuck = 1;
        ms_play(1, 110, 220, 25);
        show_status();
    }
}

static void play(void)
{
    int old_paddle, old_x, old_y;

    score = level = 0;
    lives = 3;
    paddle = 160 - PADDLE_W / 2;
    heading = 0;
    new_level();
    while (!quit && lives) {
        old_x = ball.x;
        old_y = ball.y;
        old_paddle = paddle;
        read_input();
        paddle += heading;
        if (paddle < 0)
            paddle = 0;
        if (paddle > 320 - PADDLE_W)
            paddle = 320 - PADDLE_W;
        move_ball();
        if (!bricks_left) {
            ms_play(1, 880, 220, 20);
            new_level();
            continue;
        }
        ms_frame();                             /* draw right after this: no flicker */
        ms_box(old_x, old_y, BALL, BALL, NAVY);
        if (paddle > old_paddle)
            ms_box(old_paddle, PADDLE_Y, paddle - old_paddle, 6, NAVY);
        else
            ms_box(paddle + PADDLE_W, PADDLE_Y, old_paddle - paddle, 6, NAVY);
        ms_box(paddle, PADDLE_Y, PADDLE_W, 6, GREY);
        ms_sprites(&ball, 1);
    }
}

int main(void)
{
    ms_screen(2);
    ms_palette(colors, 0, 16);
    ask("BRICK BREAK");
    while (!quit) {
        play();
        if (!quit)
            ask(" GAME OVER ");
    }
    return 0;
}

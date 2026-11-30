import pygame as pg  # import the pygame package
import random

pg.init()  # Initializes all pygame modules

# Main window
width = 1280
height = 720
screen = pg.display.set_mode((width, height))
pg.display.set_caption("Brick Breaker")
icon = pg.image.load("../assets/Ball_icon.png")
pg.display.set_icon(icon)

clock = pg.time.Clock()  # Controls the frame rate of the game

# Stretch the background to fit the window size
surface = pg.transform.scale(pg.image.load("../assets/Notebook.jpg"), (width, height))
heart_img = pg.image.load("../assets/heart.png")  # load once, not every frame
score_font = pg.font.SysFont("Helvetica", 30)
# SOunds: Paddle hit, Brick Hit, Lose life:
paddle_sound = pg.mixer.Sound("../assets/paddle_hit.mp3")
brick_sound = pg.mixer.Sound("../assets/Brick_hit.mp3")
hurt_sound = pg.mixer.Sound("../assets/Hurt_sound.mp3")

# Sprite sheet: load the whole picture once, then cut pieces out of it
# (convert_alpha() must come AFTER set_mode)
sheet = pg.image.load("../assets/breakout_pieces.png").convert_alpha()
# pg.Rect(x, y, width, height): x and y are the top-left corner of the piece
# If the cut looks off, change these four numbers by 1 or 2 pixels
blue_paddle = sheet.subsurface(pg.Rect(9, 151, 63, 20)).copy()

# Brick grid settings (10 x 10 = 100 bricks)
gap = 4
cols, rows = 10, 10
grid_height = int(height * 0.5)                      # bricks cover the top half
brick_w = (width - gap * (cols - 1)) // cols         # 124 px
brick_h = (grid_height - gap * (rows - 1)) // rows   # 32 px
grid_w = cols * brick_w + (cols - 1) * gap
start_x = (width - grid_w) // 2
start_y = 45  # leaves room at the top for the score

# Power-up settings
powerup_chance = 0.13  # 13% chance a broken brick drops a power-up
size_boost = 1.3       # each power-up makes the ball 30% bigger
max_ball_size = 2.0    # the ball can never get bigger than 2x its normal size


# Create the ball object
class Ball(pg.sprite.Sprite):
    def __init__(self):
        super().__init__()
        image = pg.image.load("../assets/ball.png")
        w, h = image.get_size()
        # Keep the normal-size picture so we always resize from it (stays sharp)
        self.base_image = pg.transform.scale(image, (w * 2, h * 2))  # twice as big
        self.size = 1.0  # 1.0 = normal size
        self.image = self.base_image
        self.rect = self.image.get_rect(midbottom=(width // 2, height - 60))
        self.x_vel = 5   # horizontal speed
        self.y_vel = -5  # vertical speed (negative = up)

    # Makes the ball bigger (called when the paddle catches a power-up)
    def grow(self):
        self.size = min(self.size * size_boost, max_ball_size)
        w, h = self.base_image.get_size()
        center = self.rect.center  # grow from the middle of the ball
        self.image = pg.transform.scale(self.base_image, (int(w * self.size), int(h * self.size)))
        self.rect = self.image.get_rect(center=center)
        self.rect.clamp_ip(pg.Rect(0, 0, width, height))  # keep it inside the window

    # Runs every frame
    def update(self):
        global score
        self.rect.x += self.x_vel
        self.rect.y += self.y_vel

        if self.rect.left <= 0 or self.rect.right >= width:
            self.x_vel *= -1  # bounce off the side walls
        if self.rect.top <= 0:
            self.y_vel *= -1  # bounce off the top

        hit_bricks = pg.sprite.spritecollide(self, brick_group, dokill=True)
        if hit_bricks:
            brick_sound.play()
            self.y_vel *= -1  # hit a brick: remove it and reverse direction
            for brick in hit_bricks:
                score += brick.points
                if random.random() < powerup_chance:  # chance to drop a power-up
                    powerup_group.add(PowerUp(brick.rect.centerx, brick.rect.centery))

        if pg.sprite.collide_mask(self, paddle):
            if self.y_vel > 0:  # only when the ball is coming down, so it plays once per hit
                paddle_sound.play()
            self.y_vel = -abs(self.y_vel)  # always bounce upward off the paddle


# Create the paddle object
class Paddle(pg.sprite.Sprite):
    def __init__(self):
        super().__init__()
        image = blue_paddle  # cut from the sprite sheet
        w, h = image.get_size()
        self.image = pg.transform.scale(image, (w * 2, h * 2))  # twice as big
        self.rect = self.image.get_rect(midbottom=(width // 2, height - 14))

    def movement(self):
        if pressed_left and self.rect.left > 0:
            self.rect.x -= 8
        if pressed_right and self.rect.right < width:
            self.rect.x += 8


# Create a brick object
# Modifies the Color in any order so that it could appear in any brick
colors = ["#ae4308", "#e63946", "#f4a261", "#2a9d8f", "#457b9d"]
points = {
    "#ae4308": 5,
    "#e63946": 10,
    "#f4a261": 15,
    "#2a9d8f": 20,
    "#457b9d": 35
}

class Brick(pg.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pg.Surface((brick_w, brick_h))
        color = random.choice(colors)
        self.image.fill(color)  # picks one colour from the list
        self.points = points[color]
        self.rect = self.image.get_rect(topleft=(x, y))


# Big Ball Powerup: makes the ball bigger so it hits more bricks
class PowerUp(pg.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pg.Surface((30, 30), pg.SRCALPHA)
        pg.draw.circle(self.image, "cyan", (15, 15), 15)
        self.rect = self.image.get_rect(center=(x, y))

    def update(self):
        self.rect.y += 4  # fall down
        if self.rect.top > height:
            self.kill()  # missed it, remove it


brick_group = pg.sprite.Group()    # Created once, so the Ball class can always see it
powerup_group = pg.sprite.Group()  # holds all falling power-ups


# Builds the bricks. It is a function so we can call it again when the player tries again
def build_bricks():
    brick_group.empty()    # Remove any bricks left over from the last round
    powerup_group.empty()  # Remove any power-ups still falling
    for x in range(cols):  # 10 columns
        for y in range(rows):  # 10 rows, so 100 bricks in total
            brick_group.add(Brick(start_x + x * (brick_w + gap), start_y + y * (brick_h + gap)))


# Keyboard variables
pressed_left = False
pressed_right = False

# The game loop variables
active = False
ball_active = False
paddle_active = False
running = False
won = False  # True when all the bricks are gone, which shows the You Win screen

# Lives counter
lives = 3

score = 0

# Main loop variable
flag = True

build_bricks()  # Make the bricks for the first round

# Main loop
while flag:
    for event in pg.event.get():
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_LEFT:
                pressed_left = True
            elif event.key == pg.K_RIGHT:
                pressed_right = True
            elif event.key == pg.K_SPACE:
                if not active and not won:  # Space does nothing on the You Win screen
                    active = True
                    running = True
                    ball_group = pg.sprite.Group()
                    ball_group.add(Ball())  # a new ball always starts at normal size
                    paddle = Paddle()
                    powerup_group.empty()
            elif event.key == pg.K_RETURN:
                if won:  # Enter on the You Win screen means try again
                    # Reset everything back to the start
                    won = False  # Leave the You Win screen
                    active = False  # Go back to the start screen
                    running = False  # Shows "Hit Space to Start Game" again
                    ball_active = False
                    paddle_active = False
                    lives = 3  # Give back all 3 lives
                    score = 0
                    build_bricks()  # Bring back all 100 bricks
                else:  # Otherwise Enter launches the ball like before
                    ball_active = True
                    paddle_active = True

        elif event.type == pg.KEYUP:
            if event.key == pg.K_LEFT:
                pressed_left = False
            elif event.key == pg.K_RIGHT:
                pressed_right = False

        if event.type == pg.QUIT:
            flag = False

    if won:
        # You win screen (checked first so it takes over the whole window)
        screen.fill("#ADD8E6")  # Clear the screen with the light blue colour
        font = pg.font.SysFont("Helvetica", 70)  # Big font for the title
        win_text = font.render("You Win!", True, "green")
        # Place the title in the middle of the screen, slightly above the centre
        screen.blit(win_text, win_text.get_rect(center=(width // 2, height // 2 - 40)))

        font = pg.font.SysFont("Helvetica", 35)  # Smaller font for the instruction
        again_text = font.render("Press Enter to Try Again", True, "red")
        # Place the instruction below the title
        screen.blit(again_text, again_text.get_rect(center=(width // 2, height // 2 + 40)))

    elif active:
        # Game loop
        if ball_active:
            ball_group.update()
        if paddle_active:
            paddle.movement()

        if ball_active:
            powerup_group.update()  # makes the power-ups fall
            # Paddle caught a power-up: the ball gets bigger
            if pg.sprite.spritecollide(paddle, powerup_group, dokill=True):
                for b in ball_group.sprites():
                    b.grow()

        if len(brick_group) == 0:  # no bricks left: you win
            won = True  # Switch to the You Win screen on the next frame
            active = False  # Stop the game loop

        screen.blit(surface, (0, 0))
        screen.blit(paddle.image, paddle.rect)
        ball_group.draw(screen)
        brick_group.draw(screen)
        powerup_group.draw(screen)

        if not ball_active:
            font = pg.font.SysFont("Times New Roman", 40)
            text = font.render("Hit Enter to Start", True, "red")
            screen.blit(text, text.get_rect(center=(width // 2, int(height * 0.65))))

        for i in range(lives):
            screen.blit(heart_img, heart_img.get_rect(bottomleft=(i * 21, height)))

        score_text = score_font.render(f"Score: {score}", True, "black")
        screen.blit(score_text, score_text.get_rect(topright=(width - 15, 10)))

        for b in ball_group.sprites():
            if b.rect.top >= height:
                hurt_sound.play()# the ball fell off the bottom
                b.kill()

        if len(ball_group) == 0 and not won:  # the ball is gone: lose a life
            lives -= 1
            active = False

    else:
        ball_active = False
        paddle_active = False

        font = pg.font.SysFont("Times New Roman", 35, bold=True)
        text1 = font.render("Hit Space to Retry", True, "red")
        text2 = font.render("Hit Space to Start Game", True, "red")
        center = (width // 2, height // 2)

        screen.blit(surface, (0, 0))
        screen.blit(text1, text1.get_rect(center=center))

        if not running:
            screen.blit(surface, (0, 0))
            screen.blit(text2, text2.get_rect(center=center))

        if lives < 0:
            flag = False

    pg.display.update()
    clock.tick(60)

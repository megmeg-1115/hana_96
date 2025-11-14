import pygame
import random
import math

# 画面サイズ（少し小さめ&下をカット）
WIDTH = 800
HEIGHT = 480
FPS = 60

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("水やり花畑")
clock = pygame.time.Clock()

# 地面の高さ（下の余白を減らす）
GROUND_Y = int(HEIGHT * 0.68)

# 色
SKY_TOP = (210, 235, 255)
SKY_BOTTOM = (235, 245, 255)
GRASS = (205, 235, 210)
SOIL = (180, 150, 120)

STEM_COLOR = (70, 140, 90)
LEAF_COLOR = (90, 160, 100)

PETAL_COLORS = [
    (255, 190, 200),
    (255, 210, 225),
    (255, 220, 180),
    (255, 245, 190),
    (210, 230, 255),
    (220, 210, 255),
    (205, 235, 210),
]

CENTER_COLORS = [
    (250, 235, 150),
    (245, 220, 130),
    (240, 205, 160),
]

MAX_PLANTS = 200
MAX_DROPS = 80
MAX_SPARKLES = 400


def create_background():
    """一度だけ背景を描く"""
    bg = pygame.Surface((WIDTH, HEIGHT)).convert_alpha()

    # 空のグラデーション
    for y in range(GROUND_Y):
        t = y / max(GROUND_Y, 1)
        r = int(SKY_TOP[0] * (1 - t) + SKY_BOTTOM[0] * t)
        g = int(SKY_TOP[1] * (1 - t) + SKY_BOTTOM[1] * t)
        b = int(SKY_TOP[2] * (1 - t) + SKY_BOTTOM[2] * t)
        pygame.draw.line(bg, (r, g, b), (0, y), (WIDTH, y))

    # 遠くの丘
    hill_color1 = (190, 225, 195)
    hill_color2 = (180, 215, 190)
    pygame.draw.ellipse(bg, hill_color1, (-140, GROUND_Y - 70, 450, 140))
    pygame.draw.ellipse(bg, hill_color2, (320, GROUND_Y - 65, 480, 130))

    # 太陽
    sun_center = (70, 70)
    pygame.draw.circle(bg, (255, 245, 200), sun_center, 32)
    halo = pygame.Surface((150, 150), pygame.SRCALPHA)
    pygame.draw.circle(halo, (255, 245, 200, 70), (75, 75), 75)
    bg.blit(halo, (sun_center[0] - 75, sun_center[1] - 75))

    # 草原
    pygame.draw.rect(bg, GRASS, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))

    # 土のライン
    pygame.draw.rect(bg, SOIL, (0, GROUND_Y - 6, WIDTH, 10))

    # 草のムラ（固定シードで模様を一定に）
    rnd = random.Random(1234)
    for _ in range(45):
        x = rnd.randint(0, WIDTH)
        y = rnd.randint(GROUND_Y, HEIGHT)
        w = rnd.randint(40, 110)
        h = rnd.randint(10, 35)
        alpha = rnd.randint(15, 35)
        color = (235, 250, 235, alpha)
        temp = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(temp, color, (0, 0, w, h))
        bg.blit(temp, (x - w // 2, y - h // 2))

    # 雲
    cloud_x_list = [int(WIDTH * 0.22), int(WIDTH * 0.5), int(WIDTH * 0.78)]
    cloud_y_list = [80, 60, 78]
    for i in range(3):
        cx = cloud_x_list[i]
        cy = cloud_y_list[i]
        for j in range(4):
            offset_x = j * 35
            offset_y = [0, -3, 2, -1][j]
            radius = 28 + [0, 4, -3, 2][j]
            pygame.draw.circle(
                bg,
                (255, 255, 255),
                (cx + offset_x, cy + offset_y),
                radius,
            )

    return bg


BACKGROUND = create_background()


class WaterDrop:
    def __init__(self, x):
        self.x = x
        self.y = -20
        self.radius = 6
        self.speed = random.uniform(250, 330)
        self.alive = True

    def update(self, dt_sec):
        self.y += self.speed * dt_sec
        if self.y > HEIGHT + 20:
            self.alive = False

    def hit_ground(self):
        return self.y >= GROUND_Y - 4

    def draw(self, surface):
        pygame.draw.circle(
            surface,
            (150, 190, 255),
            (int(self.x), int(self.y)),
            self.radius,
        )
        pygame.draw.circle(
            surface,
            (230, 245, 255),
            (int(self.x - self.radius // 3), int(self.y - self.radius // 3)),
            max(1, self.radius // 2),
        )


class Sparkle:
    """花のまわりで光るキラキラ"""

    def __init__(self, x, y):
        self.x = x + random.uniform(-4, 4)
        self.y = y - random.uniform(0, 6)
        self.vy = random.uniform(-25, -45)
        self.life = 0.0
        self.max_life = random.uniform(0.7, 1.3)
        self.radius = random.randint(2, 4)

        # 自前の小さな光の絵
        size = self.radius * 4
        self.surface = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, size // 2
        for r in range(self.radius * 2, 0, -1):
            t = r / (self.radius * 2)
            alpha = int(180 * (1 - t))
            color = (255, 255, 240, alpha)
            pygame.draw.circle(self.surface, color, (cx, cy), r)

    @property
    def alive(self):
        return self.life < self.max_life

    def update(self, dt_sec):
        self.life += dt_sec
        self.y += self.vy * dt_sec

    def draw(self, surface):
        # だんだん透明に
        fade = max(0.0, 1.0 - self.life / self.max_life)
        if fade <= 0:
            return
        temp = self.surface.copy()
        temp.fill((255, 255, 255, int(255 * fade)), special_flags=pygame.BLEND_RGBA_MULT)
        rect = temp.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(temp, rect.topleft)


class Plant:
    """
    0: 芽
    1: 茎と葉
    2: つぼみ
    3: 花
    """

    def __init__(self, x):
        self.x = x
        self.base_y = GROUND_Y
        self.stage = 0
        self.timer = 0.0

        self.total_grow_time = random.uniform(6.0, 9.0)
        self.stage_times = [
            0.0,
            self.total_grow_time * 0.25,
            self.total_grow_time * 0.55,
            self.total_grow_time * 1.0,
        ]

        self.petal_color = random.choice(PETAL_COLORS)
        self.center_color = random.choice(CENTER_COLORS)
        self.petals = random.randint(6, 10)
        self.max_radius = random.randint(14, 26)
        self.base_angle = random.uniform(0, math.pi * 2)

        self.time = random.uniform(0, 100)
        self.sway_phase = random.uniform(0, math.pi * 2)
        self.breath_amp = random.uniform(0.03, 0.06)

        self.leaf_offset_y = random.uniform(-3, 3)

    def update(self, dt_sec):
        self.timer += dt_sec
        self.time += dt_sec

        if self.timer >= self.stage_times[3]:
            self.stage = 3
        elif self.timer >= self.stage_times[2]:
            self.stage = 2
        elif self.timer >= self.stage_times[1]:
            self.stage = 1
        else:
            self.stage = 0

    def get_head_pos(self):
        """花（または芽）の中心の基準位置（揺れる前）"""
        if self.stage == 0:
            stem_height = 16
        elif self.stage == 1:
            stem_height = 32
        else:
            stem_height = 48
        stem_top_y = self.base_y - stem_height
        return self.x, stem_top_y

    def draw(self, surface):
        sway = math.sin(self.time * 1.2 + self.sway_phase) * 1.3

        if self.stage == 0:
            stem_height = 16
        elif self.stage == 1:
            stem_height = 32
        else:
            stem_height = 48

        stem_top_y = self.base_y - stem_height

        # 茎
        pygame.draw.line(
            surface,
            STEM_COLOR,
            (int(self.x + sway), self.base_y),
            (int(self.x + sway), int(stem_top_y)),
            3,
        )

        # 葉
        leaf_y = self.base_y - stem_height * 0.5 + self.leaf_offset_y
        for side in (-1, 1):
            leaf_surface = pygame.Surface((28, 16), pygame.SRCALPHA)
            pygame.draw.ellipse(leaf_surface, LEAF_COLOR, (0, 0, 28, 16))
            angle = 22 * side
            rotated = pygame.transform.rotate(leaf_surface, angle)
            rect = rotated.get_rect(
                center=(int(self.x + sway + side * 10), int(leaf_y))
            )
            surface.blit(rotated, rect.topleft)

        # 先端部分
        if self.stage == 0:
            pygame.draw.circle(
                surface,
                LEAF_COLOR,
                (int(self.x + sway), int(stem_top_y)),
                5,
            )
            return

        if self.stage == 1:
            pygame.draw.circle(
                surface,
                LEAF_COLOR,
                (int(self.x + sway), int(stem_top_y)),
                6,
            )
            return

        if self.stage == 2:
            pygame.draw.circle(
                surface,
                self.petal_color,
                (int(self.x + sway), int(stem_top_y)),
                7,
            )
            return

        # 花
        breath = 1.0 + math.sin(self.time * 2.0) * self.breath_amp
        radius = self.max_radius * breath

        for i in range(self.petals):
            angle = self.base_angle + (math.pi * 2 / self.petals) * i
            petal_dist = radius * 0.7
            px = self.x + sway + math.cos(angle) * petal_dist
            py = stem_top_y + math.sin(angle) * petal_dist

            petal_w = radius * 1.1
            petal_h = radius * 0.9

            petal_surface = pygame.Surface(
                (int(petal_w * 2), int(petal_h * 2)),
                pygame.SRCALPHA,
            )
            petal_rect = pygame.Rect(0, 0, int(petal_w * 2), int(petal_h * 2))

            color = (*self.petal_color, 215)
            pygame.draw.ellipse(petal_surface, color, petal_rect)

            rotated = pygame.transform.rotate(
                petal_surface,
                -math.degrees(angle),
            )
            rect = rotated.get_rect(center=(px, py))
            surface.blit(rotated, rect.topleft)

        center_r = int(radius * 0.4)
        pygame.draw.circle(
            surface,
            self.center_color,
            (int(self.x + sway), int(stem_top_y)),
            center_r,
        )


def main():
    drops = []
    plants = []
    sparkles = []
    running = True

    while running:
        dt_ms = clock.tick(FPS)
        dt_sec = dt_ms / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                x, y = event.pos
                if len(drops) < MAX_DROPS:
                    drops.append(WaterDrop(x))

        # 水滴
        new_drops = []
        for d in drops:
            d.update(dt_sec)
            if d.hit_ground():
                d.alive = False
                if len(plants) < MAX_PLANTS:
                    plants.append(Plant(d.x))
                else:
                    plants.pop(0)
                    plants.append(Plant(d.x))
            if d.alive:
                new_drops.append(d)
        drops = new_drops

        # 植物 & キラキラ生成
        for p in plants:
            p.update(dt_sec)
            # 花になっているものの上でランダムに光る
            if p.stage == 3 and len(sparkles) < MAX_SPARKLES:
                if random.random() < 0.02:  # きらきらの出現頻度
                    hx, hy = p.get_head_pos()
                    sparkles.append(Sparkle(hx, hy))

        # キラキラ更新
        new_sparkles = []
        for s in sparkles:
            s.update(dt_sec)
            if s.alive:
                new_sparkles.append(s)
        sparkles = new_sparkles

        # 描画
        screen.blit(BACKGROUND, (0, 0))

        for p in plants:
            p.draw(screen)

        for d in drops:
            d.draw(screen)

        for s in sparkles:
            s.draw(screen)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()

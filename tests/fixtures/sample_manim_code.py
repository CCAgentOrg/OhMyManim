from manim import *


class Introduction(Scene):
    def construct(self):
        title = Text("Photosynthesis", font_size=48).to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=1)
        self.wait(2)
        
        subtitle = Text("How plants make food", font_size=24)
        subtitle.next_to(title, DOWN, buff=0.5)
        self.play(FadeIn(subtitle), run_time=0.5)
        self.wait(2)
        
        self.play(FadeOut(title), FadeOut(subtitle), run_time=0.5)


class Sunlight(Scene):
    def construct(self):
        title = Text("Sunlight Energy", font_size=36).to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=1)
        self.wait(1)
        
        sun = Circle(radius=0.5, color=YELLOW).shift(LEFT * 3)
        self.play(Create(sun), run_time=1)
        self.wait(1)
        
        arrow = Arrow(start=sun.get_right(), end=RIGHT * 2, color=ORANGE)
        self.play(GrowArrow(arrow), run_time=1)
        self.wait(1)
        
        text = Text("Light Energy", font_size=24).shift(RIGHT * 2)
        self.play(Write(text), run_time=0.5)
        self.wait(2)
        
        self.play(FadeOut(title), FadeOut(sun), FadeOut(arrow), FadeOut(text), run_time=0.5)


class Process(Scene):
    def construct(self):
        title = Text("The Process", font_size=36).to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=1)
        self.wait(1)
        
        equation = Text("6CO2 + 6H2O + Light → C6H12O6 + 6O2", font_size=20)
        equation.center()
        self.play(Write(equation), run_time=2)
        self.wait(3)
        
        self.play(FadeOut(title), FadeOut(equation), run_time=0.5)


class Conclusion(Scene):
    def construct(self):
        title = Text("Key Takeaways", font_size=36).to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=1)
        self.wait(1)
        
        points = [
            "• Plants convert sunlight to energy",
            "• CO2 + H2O → Glucose + Oxygen",
            "• Essential for life on Earth"
        ]
        
        for i, point in enumerate(points):
            text = Text(point, font_size=20).shift(DOWN * 1.5 + DOWN * i)
            self.play(FadeIn(text), run_time=0.5)
            self.wait(1)
        
        self.wait(2)

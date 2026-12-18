import unittest
from PIL import Image, ImageDraw
from detector import selection_box, Monitor


class DetectionTests(unittest.TestCase):
    def test_every_slot_and_window_size(self):
        for w,h,side in [(1920,1080,60),(1280,720,40),(800,600,45),(500,350,28),(360,240,20),(2560,1440,75)]:
            for slot in range(7):
                with self.subTest(w=w,h=h,slot=slot):
                    img=Image.new("RGB",(w,h),(12,64,21))
                    draw=ImageDraw.Draw(img)
                    x=(w-7*(side+5))//2+slot*(side+5)
                    y=h-side-5
                    for i in range(7):
                        ix=(w-7*(side+5))//2+i*(side+5)
                        draw.ellipse((ix+side//4,y+side//4,ix+3*side//4,y+3*side//4),fill=(93,145,230))
                    draw.rectangle((x,y,x+side-1,y+side-1),outline=(94,143,230),width=max(2,side//10))
                    self.assertIsNotNone(selection_box(img))
    def test_blue_icons_are_not_selection(self):
        img=Image.new("RGB",(640,360),(12,64,21))
        d=ImageDraw.Draw(img)
        for x in range(200,460,35):
            d.ellipse((x,320,x+25,345),fill=(94,143,230))
        self.assertIsNone(selection_box(img))
    def test_missing(self):
        self.assertIsNone(selection_box(Image.new("RGB",(1280,720),(22,64,15))))
    def test_state(self):
        m=Monitor(3)
        self.assertFalse(m.observe(False,0))
        self.assertFalse(m.observe(False,10))
        m.observe(True,11); m.observe(True,11.3)
        self.assertFalse(m.observe(False,12))
        self.assertFalse(m.observe(False,14.9))
        self.assertTrue(m.observe(False,15))
        m.delivered()
        self.assertFalse(m.observe(False,50))
        m.observe(True,51); m.observe(True,52)
        self.assertFalse(m.observe(False,53))
        self.assertTrue(m.observe(False,56))
    def test_pause_resets_delay(self):
        m=Monitor(3)
        m.observe(True,0); m.observe(True,1)
        m.observe(False,2); m.observe(None,3)
        self.assertFalse(m.observe(False,100))
        self.assertTrue(m.observe(False,103))
    def test_switching_slots(self):
        m=Monitor(3)
        m.observe(True,0);m.observe(True,1);m.observe(False,2)
        m.observe(True,2.4);m.observe(True,2.7)
        self.assertFalse(m.observe(False,4))

if __name__=="__main__":
    unittest.main()

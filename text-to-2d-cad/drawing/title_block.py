from parser.models import ParsedComponent

def build_title_block_text(component: ParsedComponent) -> list[dict]:
    tb_x = 250.0
    tb_y = 0.0
    tb_w = 420.0 - tb_x - 5
    tb_h = 40.0 - 5
    mid_x = tb_x + tb_w * 0.4
    desc = component.description
    
    return [
        {"x": tb_x + 5, "y": tb_y + 5 + tb_h*0.75, "text": "Part Number", "style": "title_block"},
        {"x": tb_x + 5, "y": tb_y + 5 + tb_h*0.45, "text": desc.drawing_number, "style": "title_block"},
        {"x": mid_x + 5, "y": tb_y + 5 + tb_h*0.75, "text": "Sheet size", "style": "title_block"},
        {"x": mid_x + 5, "y": tb_y + 5 + tb_h*0.45, "text": "A3", "style": "title_block"},
        {"x": tb_x + 5, "y": tb_y + 5 + tb_h*0.20, "text": f"DRAWING SCALE : {desc.scale}", "style": "title_block"},
        {"x": mid_x + 5, "y": tb_y + 5 + tb_h*0.20, "text": "ALL DIMENSIONS ARE IN mm", "style": "title_block"},
        {"x": tb_x - 35, "y": tb_y + 5 + tb_h*0.5, "text": "BM", "style": "logo"}
    ]

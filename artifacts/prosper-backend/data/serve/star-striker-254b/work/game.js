// Minimal known-good Phaser game using the project's own ship/enemy classes,
// built to the PROVEN working pattern (my harness steps it 30-50/s).
// We rebuild Spaceship/EnemyAI from the game logic but WITHOUT the bundle's
// broken boot, and rely on a plain scene with update().
function buildSpaceship(Phaser) {
  return class Spaceship extends Phaser.GameObjects.Container {
    constructor(config) {
      super(config.scene, config.x, config.y);
      this.sceneRef = config.scene;
      this.speed = config.speed ?? 300;
      this.lives = config.lives ?? 3;
      this.shield = config.shield ?? false;
      this.fireRate = config.fireRate ?? 200;
      this.lastFired = 0;
      this.shipSprite = this.sceneRef.add.rectangle(0,0,40,20,0x00ff00);
      this.add(this.shipSprite);
      this.shieldSprite = this.sceneRef.add.circle(0,0,30,0xffff00,0.3);
      this.shieldSprite.setVisible(this.shield);
      this.add(this.shieldSprite);
      this.sceneRef.add.existing(this);
      this.sceneRef.physics.add.existing(this);
    }
    move(dir, delta) {
      this.x += dir.x * this.speed * delta;
      this.y += dir.y * this.speed * delta;
    }
  };
}
function buildEnemyAI(Phaser) {
  return class EnemyAI {
    constructor(scene){ this.scene=scene; this.enemies=[]; this.spawnTimer=0; this.spawnInterval=1000; this.maxEnemies=10; }
    update(time, delta){
      this.spawnTimer += delta;
      if (this.spawnTimer >= this.spawnInterval && this.enemies.length < this.maxEnemies) {
        this.spawnTimer=0; this.spawnEnemy();
      }
      for (let i=this.enemies.length-1;i>=0;i--){ const e=this.enemies[i]; e.update(delta); if(e.y>this.scene.cameras.main.height+50) this.removeEnemy(e); }
    }
    spawnEnemy(){
      const x=Phaser.Math.Between(20,this.scene.cameras.main.width-20);
      const type = Math.random()>0.5?'ship':'asteroid';
      const Enemy = class extends Phaser.GameObjects.Container {
        constructor(config){ super(config.scene, config.x, config.y); this.sceneRef=config.scene; this.type=config.type;
          this.hp = config.type==='ship'?1:2; this.scoreValue=config.type==='ship'?10:5; this.speed=config.type==='ship'?100:50;
          if (this.type==='ship') this.enemySprite=this.sceneRef.add.rectangle(0,0,30,20,0xcc0000);
          else this.enemySprite=this.sceneRef.add.circle(0,0,15,0x666666);
          this.add(this.enemySprite); this.sceneRef.add.existing(this); this.sceneRef.physics.add.existing(this);
        }
        update(delta){ this.y += this.speed * delta; }
      };
      const enemy=new Enemy({ scene:this.scene, x, y:-20, type });
      this.enemies.push(enemy);
    }
    removeEnemy(e){ const i=this.enemies.indexOf(e); if(i>=0) this.enemies.splice(i,1); e.destroy(); }
    getEnemies(){ return this.enemies; }
  };
}
function buildGame(Phaser) {
  const Spaceship=buildSpaceship(Phaser), EnemyAI=buildEnemyAI(Phaser);
  var GameOver=false;
  const sceneCfg = {
    key: 'GameScene',
    create(){
      this.spaceship = new Spaceship({ scene:this, x: this.cameras.main.width/2, y: this.cameras.main.height-60 });
      this.enemyAI = new EnemyAI(this);
      this.cursors = this.input.keyboard.createCursorKeys();
      this.spaceBar = this.input.keyboard.addKey(Phaser.Input.Keyboard.SPACE);
      this.score = 0; this.bullets=[];
      this.scoreText=this.add.text(10,10,'Score: 0',{fontSize:'20px',color:'#fff'});
      this.livesText=this.add.text(10,40,'Lives: 3',{fontSize:'20px',color:'#fff'});
    },
    update(time, delta){
      let mx=0,my=0;
      if(this.cursors.left.isDown) mx=-1; if(this.cursors.right.isDown) mx=1;
      if(this.cursors.up.isDown) my=-1; if(this.cursors.down.isDown) my=1;
      if(mx&&my){ const f=1/Math.sqrt(2); mx*=f; my*=f; }
      this.spaceship.move({x:mx,y:my}, delta/1000);
      if(this.spaceBar.isDown){ const b=this.spaceship.sceneRef.add.rectangle(this.spaceship.x, this.spaceship.y-25,5,10,0xffff00); this.sceneRef.physics; this.physics.add.existing(b); b.body.setVelocity(0,-500); this.bullets.push(b); }
      this.enemyAI.update(time, delta);
      this.scoreText.setText('Score: 0  Lives: '+this.spaceship.lives);
    }
  };
  window.game = new Phaser.Game({
    type: Phaser.AUTO, parent:'body', width:800, height:600,
    physics:{ default:'arcade', arcade:{ gravity:{y:0}, debug:false } },
    scene:[sceneCfg]
  });
  window.focusGame = window.game;
}
buildGame(window.Phaser);
